import io
import re
import pandas as pd
import streamlit as st
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

try:
    from db_config import (
        get_user,
        save_upload_history,
        save_analytics_log,
        get_upload_history,
    )
    DB_ENABLED = True
except Exception:
    DB_ENABLED = False

try:
    from alerts.telegram_email_alerts import send_email_alert, check_low_sales
    EMAIL_ENABLED = True
except Exception:
    EMAIL_ENABLED = False


st.set_page_config(page_title="RetailVision Analytics", layout="wide")

USERS = {
    "amrit.raj": {"password": "Amrit@2026", "role": "Admin"},
    "business.manager": {"password": "Manager@2026", "role": "Operations Manager"},
    "data.analyst": {"password": "Analyst@2026", "role": "Analyst"},
}

DEFAULT_FILE = "data/retail_sales_dataset.csv"


def norm(col):
    return re.sub(r"[^a-z0-9]", "", str(col).lower())


def clean_columns(df):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def read_file(uploaded):
    if uploaded is None:
        return pd.read_csv(DEFAULT_FILE)

    if uploaded.name.endswith(".csv"):
        return pd.read_csv(uploaded)

    return pd.read_excel(uploaded)


def find_col(df, names):
    lookup = {norm(c): c for c in df.columns}

    for name in names:
        key = norm(name)
        if key in lookup:
            return lookup[key]

    return None


def detect_dataset_type(df):
    cols = {norm(c): c for c in df.columns}

    if "orderdate" in cols and "sales" in cols and "profit" in cols:
        return "retail"

    if ("team1" in cols and "team2" in cols and "winner" in cols) or (
        "batsman" in cols and "bowler" in cols
    ):
        return "ipl"

    if len(df.select_dtypes(include="number").columns) > 0:
        return "generic"

    return "unknown"


def authenticate_user(username, password):
    if DB_ENABLED:
        try:
            user = get_user(username, password)
            if user:
                return user
        except Exception as error:
            st.warning("Database login unavailable. Local login is being used.")
            print("Database login error:", error)

    if username in USERS and USERS[username]["password"] == password:
        return {
            "username": username,
            "role": USERS[username]["role"],
        }

    return None


def save_login_log(username):
    if DB_ENABLED:
        try:
            save_analytics_log(username, "Logged in")
        except Exception as error:
            print("Login log error:", error)


def save_upload_log(username, file_name, dataset_type):
    if DB_ENABLED:
        try:
            save_upload_history(username, file_name, dataset_type)
        except Exception as error:
            print("Upload history error:", error)


def get_history_data():
    if DB_ENABLED:
        try:
            return get_upload_history()
        except Exception as error:
            print("Upload history fetch error:", error)

    return []


def send_upload_email(username, file_name, dataset_type):
    if not EMAIL_ENABLED:
        return False

    try:
        subject = "RetailVision Analytics - File Upload Notification"
        body = f"""
A new file was uploaded in RetailVision Analytics.

User: {username}
File Name: {file_name}
Dataset Type: {dataset_type}
"""
        return send_email_alert(
            "YOUR_GMAIL@gmail.com",
            subject,
            body,
        )
    except Exception as error:
        print("Upload email error:", error)
        return False


def login():
    st.title("RetailVision Analytics Login")
    st.info("Use your assigned workspace credentials to continue.")

    login_type = st.radio(
        "Login Method",
        ["Password Login", "OTP Demo", "Google Login Demo"],
    )

    username = st.text_input("Username / Email")

    if login_type == "Password Login":
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            user = authenticate_user(username, password)

            if user:
                st.session_state.logged_in = True
                st.session_state.user = user["username"]
                st.session_state.role = user["role"]

                save_login_log(user["username"])

                st.rerun()
            else:
                st.error("Invalid username or password.")

    elif login_type == "OTP Demo":
        st.warning("Demo OTP: 123456")
        otp = st.text_input("Enter OTP")

        if st.button("Verify OTP"):
            if otp == "123456":
                st.session_state.logged_in = True
                st.session_state.user = username or "workspace.user"
                st.session_state.role = "Analyst"
                st.rerun()
            else:
                st.error("Invalid OTP")

    else:
        st.info("Google sign-in integration can be added for production use.")

        if st.button("Continue Demo Google Login"):
            st.session_state.logged_in = True
            st.session_state.user = username or "google.user"
            st.session_state.role = "Operations Manager"
            st.rerun()


def sentiment(text):
    positive = [
        "excellent",
        "great",
        "good",
        "best",
        "amazing",
        "comfortable",
        "useful",
        "nice",
        "fast",
    ]

    negative = ["poor", "bad", "expensive"]

    text = str(text).lower()

    if any(word in text for word in positive):
        return "Positive"

    if any(word in text for word in negative):
        return "Negative"

    return "Neutral"


def make_pdf(title, lines):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    _, height = letter

    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 50, title)

    c.setFont("Helvetica", 12)
    y = height - 90

    for line in lines:
        c.drawString(50, y, str(line)[:95])
        y -= 20

        if y < 50:
            c.showPage()
            y = height - 50

    c.save()
    buffer.seek(0)
    return buffer


def retail_insights(df, sales, profit, region, category, product, month_col=None):
    results = []

    if region:
        results.append(f"Best region by sales: {df.groupby(region)[sales].sum().idxmax()}")

    if category:
        results.append(
            f"Top category by profit: {df.groupby(category)[profit].sum().idxmax()}"
        )

    if product:
        results.append(f"Top product by sales: {df.groupby(product)[sales].sum().idxmax()}")

    if month_col:
        results.append(
            f"Highest sales month: {df.groupby(month_col)[sales].sum().idxmax()}"
        )

    return results


def retail_forecast(df, sales, month_num):
    monthly = df.groupby(month_num, as_index=False)[sales].sum()

    if len(monthly) < 2:
        return None, None, None

    lr = LinearRegression()
    rf = RandomForestRegressor(n_estimators=50, random_state=42)

    x = monthly[[month_num]]
    y = monthly[sales]

    lr.fit(x, y)
    rf.fit(x, y)

    next_month = min(12, int(monthly[month_num].max()) + 1)

    return next_month, lr.predict([[next_month]])[0], rf.predict([[next_month]])[0]


def customer_segments(df, customer, sales, profit, qty):
    customer_df = df.groupby(customer, as_index=False).agg(
        {
            sales: "sum",
            profit: "sum",
            qty: "sum",
        }
    )

    if len(customer_df) < 3:
        customer_df["Segment"] = "Regular"
        return customer_df

    model = KMeans(n_clusters=3, random_state=42, n_init=10)
    customer_df["Cluster"] = model.fit_predict(customer_df[[sales, profit, qty]])

    cluster_order = (
        customer_df.groupby("Cluster")[sales]
        .mean()
        .sort_values()
        .index
        .tolist()
    )

    labels = {
        cluster_order[0]: "Low Value",
        cluster_order[1]: "Regular",
        cluster_order[2]: "Premium",
    }

    customer_df["Segment"] = customer_df["Cluster"].map(labels)

    return customer_df.drop(columns=["Cluster"])


def retail_dashboard(df):
    st.header("RetailVision Business Dashboard")

    order_date = find_col(df, ["Order_Date", "Order Date", "Date"])
    sales = find_col(df, ["Sales", "Revenue", "Amount"])
    profit = find_col(df, ["Profit", "Margin"])
    region = find_col(df, ["Region", "Zone"])
    state = find_col(df, ["State"])
    category = find_col(df, ["Category", "Segment"])
    product = find_col(df, ["Product", "Item"])
    customer = find_col(df, ["Customer_ID", "Customer ID", "Customer"])
    qty = find_col(df, ["Quantity", "Qty"])
    feedback = find_col(df, ["Feedback", "Review", "Comments"])

    if not all([order_date, sales, profit]):
        st.error("Retail dashboard requires Order_Date, Sales and Profit columns.")
        st.dataframe(df.head())
        return

    df[order_date] = pd.to_datetime(df[order_date], errors="coerce")
    df["Month"] = df[order_date].dt.strftime("%b")
    df["Month_Num"] = df[order_date].dt.month

    tabs = st.tabs(
        [
            "Executive Dashboard",
            "Power BI Guide",
            "Sales Forecasting",
            "Customer Segments",
            "Review Sentiment",
            "Regional Analytics",
            "Reports",
            "Business Insights Assistant",
            "Admin Panel",
            "Plans",
        ]
    )

    with tabs[0]:
        c1, c2, c3, c4 = st.columns(4)

        total_sales_value = int(df[sales].sum())

        c1.metric("Total Sales", f"₹ {total_sales_value:,}")
        c2.metric("Total Profit", f"₹ {int(df[profit].sum()):,}")
        c3.metric("Orders", len(df))
        c4.metric("Customers", df[customer].nunique() if customer else "N/A")

        if total_sales_value < 100000:
            st.warning("Sales are currently below the expected threshold.")

            if EMAIL_ENABLED:
                if st.button("Send Low Sales Alert"):
                    try:
                        check_low_sales(total_sales_value)
                        st.success("Low sales alert process completed.")
                    except Exception as error:
                        st.error("Email alert failed. Check email configuration.")
                        print("Low sales email error:", error)

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Monthly Sales")
            st.line_chart(df.groupby("Month_Num")[sales].sum())

        with col2:
            if region:
                st.subheader("Region Sales")
                st.bar_chart(df.groupby(region)[sales].sum())

        if product:
            st.subheader("Top Products")
            st.bar_chart(
                df.groupby(product)[sales]
                .sum()
                .sort_values(ascending=False)
                .head(10)
            )

        st.subheader("Business Insights")
        for item in retail_insights(df, sales, profit, region, category, product, "Month"):
            st.success(item)

    with tabs[1]:
        st.subheader("Power BI Integration Guide")
        st.write(
            "Use the dataset to create DAX measures, slicers and dashboard pages in Power BI."
        )
        st.code(
            "Total Sales = SUM(retail_sales_dataset[Sales])\n"
            "Total Profit = SUM(retail_sales_dataset[Profit])"
        )

    with tabs[2]:
        st.subheader("Sales Forecasting")

        month, lr_value, rf_value = retail_forecast(df, sales, "Month_Num")

        if month:
            c1, c2 = st.columns(2)
            c1.metric(f"Linear Regression Forecast - Month {month}", f"₹ {int(lr_value):,}")
            c2.metric(f"Random Forest Forecast - Month {month}", f"₹ {int(rf_value):,}")
        else:
            st.warning("Forecasting requires at least two months of data.")

    with tabs[3]:
        st.subheader("Customer Segmentation")

        if all([customer, sales, profit, qty]):
            seg = customer_segments(df, customer, sales, profit, qty)
            st.dataframe(seg, use_container_width=True)
            st.bar_chart(seg.groupby("Segment")[sales].sum())
        else:
            st.warning("Customer_ID, Sales, Profit and Quantity columns are required.")

    with tabs[4]:
        st.subheader("Review Sentiment")

        if feedback:
            review_df = df[[feedback]].copy()
            review_df["Sentiment"] = review_df[feedback].apply(sentiment)

            st.dataframe(review_df, use_container_width=True)
            st.bar_chart(review_df["Sentiment"].value_counts())
        else:
            st.warning("Feedback or Review column not found.")

    with tabs[5]:
        st.subheader("Regional Analytics")

        if state:
            st.dataframe(
                df.groupby(state, as_index=False)[sales].sum(),
                use_container_width=True,
            )
        else:
            st.warning("State column not found.")

    with tabs[6]:
        st.subheader("Export Reports")

        lines = [
            f"Total Sales: {df[sales].sum()}",
            f"Total Profit: {df[profit].sum()}",
            f"Rows: {len(df)}",
        ] + retail_insights(df, sales, profit, region, category, product, "Month")

        st.download_button(
            "Download CSV Report",
            df.to_csv(index=False).encode("utf-8"),
            "retail_report.csv",
            "text/csv",
        )

        st.download_button(
            "Download PDF Report",
            make_pdf("Retail Analytics Report", lines),
            "retail_report.pdf",
            "application/pdf",
        )

    with tabs[7]:
        st.subheader("Business Insights Assistant")

        question = st.text_input("Ask about top product, best region, profit or sales")

        if question:
            q = question.lower()

            if "top product" in q and product:
                st.success(f"Top product: {df.groupby(product)[sales].sum().idxmax()}")

            elif "best region" in q and region:
                st.success(f"Best region: {df.groupby(region)[sales].sum().idxmax()}")

            elif "profit" in q:
                st.success(f"Total profit: ₹ {int(df[profit].sum()):,}")

            else:
                st.success(f"Total sales: ₹ {int(df[sales].sum()):,}")

    with tabs[8]:
        st.subheader("Admin Analytics Panel")

        if st.session_state.role != "Admin":
            st.warning("Only Admin can access full user and system analytics.")
        else:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "User": "amrit.raj",
                            "Role": "Admin",
                            "Status": "Active",
                        },
                        {
                            "User": "business.manager",
                            "Role": "Operations Manager",
                            "Status": "Active",
                        },
                        {
                            "User": "data.analyst",
                            "Role": "Analyst",
                            "Status": "Active",
                        },
                    ]
                ),
                use_container_width=True,
            )

            st.subheader("Recent Upload History")
            history = get_history_data()

            if history:
                st.dataframe(pd.DataFrame(history), use_container_width=True)
            else:
                st.info("No upload history available.")

    with tabs[9]:
        st.subheader("Subscription Plans")
        st.write("Starter: ₹499/month | Pro: ₹999/month | Enterprise: Custom")
        st.info("Subscription billing can be integrated in future using Razorpay or Stripe.")


def ipl_dashboard(df):
    st.header("IPL / Cricket Analytics Dashboard")

    winner = find_col(df, ["winner", "Winning Team", "match_winner"])
    venue = find_col(df, ["venue", "stadium", "ground"])
    player = find_col(df, ["player_of_match", "Player of Match", "man_of_the_match"])
    runs = find_col(df, ["runs", "total_runs", "batsman_runs"])
    batsman = find_col(df, ["batsman", "batter"])
    bowler = find_col(df, ["bowler"])

    tabs = st.tabs(
        [
            "Cricket Dashboard",
            "Player Analysis",
            "Reports",
            "Business Insights Assistant",
        ]
    )

    with tabs[0]:
        c1, c2, c3 = st.columns(3)

        c1.metric("Total Records", len(df))

        if winner:
            c2.metric("Teams", df[winner].nunique())
            c3.metric("Most Wins", df[winner].value_counts().idxmax())

        elif runs:
            c2.metric("Total Runs", int(df[runs].sum()))
            c3.metric("Average Runs", round(df[runs].mean(), 2))

        if winner:
            st.subheader("Most Winning Teams")
            st.bar_chart(df[winner].value_counts().head(10))

        if venue:
            st.subheader("Top Venues")
            st.bar_chart(df[venue].value_counts().head(10))

        if player:
            st.subheader("Top Player of Match")
            st.bar_chart(df[player].value_counts().head(10))

    with tabs[1]:
        if batsman and runs:
            st.subheader("Top Batsmen by Runs")
            st.bar_chart(
                df.groupby(batsman)[runs]
                .sum()
                .sort_values(ascending=False)
                .head(10)
            )

        if bowler:
            st.subheader("Top Bowlers by Records")
            st.bar_chart(df[bowler].value_counts().head(10))

    with tabs[2]:
        lines = [
            "Dataset: IPL",
            f"Rows: {len(df)}",
            f"Columns: {', '.join(df.columns)}",
        ]

        if winner:
            lines.append(f"Most successful team: {df[winner].value_counts().idxmax()}")

        st.download_button(
            "Download CSV Report",
            df.to_csv(index=False).encode("utf-8"),
            "ipl_report.csv",
            "text/csv",
        )

        st.download_button(
            "Download PDF Report",
            make_pdf("IPL Analytics Report", lines),
            "ipl_report.pdf",
            "application/pdf",
        )

    with tabs[3]:
        question = st.text_input("Ask about most wins, top venue or player of match")

        if question:
            q = question.lower()

            if "win" in q and winner:
                st.success(f"Most wins: {df[winner].value_counts().idxmax()}")

            elif "venue" in q and venue:
                st.success(f"Top venue: {df[venue].value_counts().idxmax()}")

            elif "player" in q and player:
                st.success(f"Top player of match: {df[player].value_counts().idxmax()}")

            else:
                st.info("Ask about wins, venue or player.")

    st.subheader("Data Preview")
    st.dataframe(df, use_container_width=True)


def generic_dashboard(df):
    st.header("Generic Excel / CSV Analytics Dashboard")
    st.info("This file does not match Retail or IPL format, so generic analysis is shown.")

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    text_cols = df.select_dtypes(exclude="number").columns.tolist()

    c1, c2, c3 = st.columns(3)

    c1.metric("Rows", len(df))
    c2.metric("Columns", len(df.columns))
    c3.metric("Numeric Columns", len(numeric_cols))

    st.subheader("Column Summary")

    st.dataframe(
        pd.DataFrame(
            {
                "Column": df.columns,
                "Missing Values": df.isna().sum().values,
                "Data Type": [str(t) for t in df.dtypes.values],
            }
        ),
        use_container_width=True,
    )

    if numeric_cols:
        selected = st.selectbox("Numeric column chart", numeric_cols)
        st.bar_chart(df[selected].head(50))

    if text_cols:
        selected_text = st.selectbox("Text column frequency", text_cols)
        st.bar_chart(df[selected_text].value_counts().head(10))

    lines = [
        "Generic dataset",
        f"Rows: {len(df)}",
        f"Columns: {', '.join(df.columns)}",
    ]

    st.download_button(
        "Download CSV Copy",
        df.to_csv(index=False).encode("utf-8"),
        "generic_data_copy.csv",
        "text/csv",
    )

    st.download_button(
        "Download PDF Summary",
        make_pdf("Generic Analytics Report", lines),
        "generic_report.pdf",
        "application/pdf",
    )

    st.dataframe(df, use_container_width=True)


if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    login()
    st.stop()

st.sidebar.success(f"{st.session_state.user} | Role: {st.session_state.role}")

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.rerun()

theme = st.sidebar.radio("Theme", ["Dark", "Light"])

if theme == "Dark":
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #0e1117;
            color: white;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

st.title("RetailVision Analytics Platform")
st.caption("Business intelligence workspace for retail, cricket and spreadsheet analytics.")

uploaded = st.sidebar.file_uploader("Upload CSV / Excel", type=["csv", "xlsx"])

try:
    df = clean_columns(read_file(uploaded))

except Exception as e:
    st.error(f"File read error: {e}")
    st.stop()

dataset_type = detect_dataset_type(df)

if uploaded is not None:
    save_upload_log(st.session_state.user, uploaded.name, dataset_type)

    if EMAIL_ENABLED:
        send_upload_email(st.session_state.user, uploaded.name, dataset_type)

st.sidebar.subheader("Upload Detection")
st.sidebar.success(f"Detected: {dataset_type.upper()}")

with st.sidebar.expander("Columns Found"):
    st.write(list(df.columns))

if dataset_type == "retail":
    retail_dashboard(df)

elif dataset_type == "ipl":
    ipl_dashboard(df)

elif dataset_type == "generic":
    generic_dashboard(df)

else:
    st.error("File format could not be identified. Upload Retail, IPL or numeric spreadsheet data.")
    st.dataframe(df.head())

with st.expander("Upload Format Help"):
    st.subheader("Retail Columns")
    st.code("Order_Date, Sales, Profit, Region, State, Category, Product, Quantity, Customer_ID, Feedback")

    st.subheader("IPL Match Columns")
    st.code("team1, team2, winner, venue, player_of_match")

    st.subheader("IPL Ball-by-ball Columns")
    st.code("batsman, bowler, runs / total_runs / batsman_runs")

    st.subheader("Generic Files")
    st.write("Any Excel or CSV file with numeric columns can be analyzed using the generic dashboard.")

st.caption("RetailVision Analytics • Business Intelligence Workspace")