
import os
import uuid

import requests
import streamlit as st


# ==========================================
# CONFIGURATION
# ==========================================

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")



CHAT_ENDPOINT = f"{API_BASE_URL}/chat"
APPROVALS_ENDPOINT = f"{API_BASE_URL}/approvals"
APPROVAL_ENDPOINT = f"{API_BASE_URL}/approval"
HEALTH_ENDPOINT = f"{API_BASE_URL}/health"
CONVERSATIONS_ENDPOINT = f"{API_BASE_URL}/conversations"
LOGIN_ENDPOINT = f"{API_BASE_URL}/auth/login"
ME_ENDPOINT = f"{API_BASE_URL}/auth/me"
ORDERS_ENDPOINT = f"{API_BASE_URL}/orders"
RETURNS_ENDPOINT = f"{API_BASE_URL}/returns"
STAFF_RETURNS_ENDPOINT = f"{API_BASE_URL}/staff/returns"
STAFF_ORDERS_ENDPOINT = f"{API_BASE_URL}/staff/orders"
STAFF_SHIPMENTS_ENDPOINT = f"{API_BASE_URL}/staff/shipments"
STAFF_REFUNDS_ENDPOINT = f"{API_BASE_URL}/staff/refunds"

USERS_ENDPOINT = f"{API_BASE_URL}/auth/users"
AUDIT_LOGS_ENDPOINT = f"{API_BASE_URL}/auth/audit-logs"
# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Multi-Agent AI Support System",
    page_icon="🤖",
    layout="centered",
)


# ==========================================
# SESSION STATE
# ==========================================

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_approval" not in st.session_state:
    st.session_state.pending_approval = None

if "conversations" not in st.session_state:
    st.session_state.conversations = []

if "initialization_done" not in st.session_state:
    st.session_state.initialization_done = False

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "current_user" not in st.session_state:
    st.session_state.current_user = None


# ==========================================
# AUTHENTICATION FUNCTIONS
# ==========================================

def get_auth_headers():
    token = st.session_state.access_token

    return {
        "Authorization": f"Bearer {token}"
    }


def login_user(email: str, password: str):
    response = requests.post(
        LOGIN_ENDPOINT,
        data={
            "username": email,
            "password": password,
        },
        timeout=30,
    )

    response.raise_for_status()

    st.session_state.access_token = response.json()["access_token"]


def fetch_current_user():
    response = requests.get(
        ME_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    st.session_state.current_user = response.json()


def logout_user():
    st.session_state.access_token = None
    st.session_state.current_user = None
    st.session_state.conversation_id = None
    st.session_state.messages = []
    st.session_state.pending_approval = None
    st.session_state.conversations = []
    st.session_state.initialization_done = False


# ==========================================
# LOGIN SCREEN
# ==========================================

if not st.session_state.access_token:
    st.title("Customer Support Login")

    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input(
            "Password",
            type="password",
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True,
        )

    if submitted:
        try:
            login_user(email.strip(), password)
            st.rerun()

        except requests.HTTPError as error:
            status_code = error.response.status_code

            try:
              detail = error.response.json().get("detail")
            except ValueError:
               detail = error.response.text

            st.error(f"Login failed: HTTP {status_code}")
            st.error(f"Details: {detail}")

        except requests.ConnectionError:
           st.error(
                 "Cannot connect to FastAPI. "
                 "Check whether the backend is running."
         )

        except requests.RequestException as error:
            st.error(f"Request failed: {error}")

    st.stop()


# ==========================================
# LOAD CURRENT USER
# ==========================================

if st.session_state.current_user is None:
    try:
        fetch_current_user()

    except requests.RequestException:
        logout_user()
        st.error(
            "Session expired. Please login again."
        )
        st.stop()


# ==========================================
# API FUNCTIONS
# ==========================================

def check_api_health():

    try:
        response = requests.get(
            HEALTH_ENDPOINT,
            timeout=5,
        )

        response.raise_for_status()
        return True

    except requests.RequestException:
        return False


def fetch_conversations():
    customer_id = st.session_state.current_user["customer_id"]

    response = requests.get(
        f"{CONVERSATIONS_ENDPOINT}/{customer_id}",
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("conversations", [])

def fetch_orders():

    response = requests.get(
        ORDERS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("orders", [])


def fetch_order_details(order_id):

    response = requests.get(
        f"{ORDERS_ENDPOINT}/{order_id}",
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("order")


def fetch_returns():

    response = requests.get(
        RETURNS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("returns", [])

def fetch_staff_returns():

    response = requests.get(
        STAFF_RETURNS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("returns", [])


def update_staff_return_status(return_id, new_status):

    response = requests.patch(
        f"{RETURNS_ENDPOINT}/{return_id}/status",
        json={"new_status": new_status},
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()

def fetch_approvals():

    response = requests.get(
        APPROVALS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=20,
    )

    response.raise_for_status()

    return response.json().get("approvals", [])


# ==========================================
# STAFF ORDERS MANAGEMENT
# ==========================================

def fetch_staff_orders():

    response = requests.get(
        STAFF_ORDERS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("orders", [])


def update_staff_order_status(order_id, new_status):

    response = requests.patch(
        f"{STAFF_ORDERS_ENDPOINT}/{order_id}/status",
        json={"new_status": new_status},
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# SHIPPING MANAGEMENT
# ==========================================

def fetch_staff_shipments():

    response = requests.get(
        STAFF_SHIPMENTS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("shipments", [])


def update_staff_shipment_status(shipment_id, new_status):

    response = requests.patch(
        f"{STAFF_SHIPMENTS_ENDPOINT}/{shipment_id}/status",
        json={"new_status": new_status},
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# REFUND MANAGEMENT
# ==========================================

def fetch_staff_refunds():

    response = requests.get(
        STAFF_REFUNDS_ENDPOINT,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get("refunds", [])


def update_staff_refund_status(return_id, new_refund_status):

    response = requests.patch(
        f"{STAFF_REFUNDS_ENDPOINT}/{return_id}/status",
        json={"new_refund_status": new_refund_status},
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# USER MANAGEMENT
# ==========================================

def fetch_users(role=None):

    params = {}

    if role is not None:
        params["role"] = role

    response = requests.get(
        USERS_ENDPOINT,
        params=params,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


def create_staff_user(email, password, role):

    response = requests.post(
        USERS_ENDPOINT,
        json={
            "email": email,
            "password": password,
            "role": role,
        },
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


def update_user(user_id, role=None, is_active=None):

    payload = {}

    if role is not None:
        payload["role"] = role

    if is_active is not None:
        payload["is_active"] = is_active

    response = requests.patch(
        f"{USERS_ENDPOINT}/{user_id}",
        json=payload,
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# AUDIT LOGS
# ==========================================

def fetch_audit_logs(limit=50, offset=0):

    response = requests.get(
        AUDIT_LOGS_ENDPOINT,
        params={
            "limit": limit,
            "offset": offset,
        },
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()


def create_new_conversation():
    response = requests.post(
        CONVERSATIONS_ENDPOINT,
        json={"title": "New Conversation"},
        headers=get_auth_headers(),
        timeout=10,
    )

    response.raise_for_status()

    return response.json()["conversation"]

def open_conversation(conversation_id):
    response = requests.get(
        f"{CONVERSATIONS_ENDPOINT}/{conversation_id}/messages",
        headers=get_auth_headers(),
        timeout=20,
    )

    response.raise_for_status()

    data = response.json()

    st.session_state.conversation_id = conversation_id
    st.session_state.messages = data.get("messages", [])
    st.session_state.pending_approval = data.get("approval_request")
    st.session_state.conversations = fetch_conversations()


def send_message(question):
    payload = {
        "question": question,
        "conversation_id": st.session_state.conversation_id,
    }

    response = requests.post(
        CHAT_ENDPOINT,
        json=payload,
        headers=get_auth_headers(),
        timeout=180,
    )

    response.raise_for_status()

    return response.json()


def submit_approval(conversation_id, approved, reason=""):

    payload = {
        "conversation_id": conversation_id,
        "approved": approved,
        "reason": reason,
    }

    response = requests.post(
        APPROVAL_ENDPOINT,
        json=payload,
        headers=get_auth_headers(),
        timeout=180,
    )

    response.raise_for_status()

    return response.json()

# ==========================================
# RESPONSE HANDLING
# ==========================================

def handle_api_response(data):

    status = data.get("status")

    if status == "completed":

        answer = data.get("answer") or "No response returned."

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer,
        })

        st.session_state.pending_approval = None

    elif status == "approval_required":

        st.session_state.pending_approval = (
            data.get("approval_request") or {}
        )

    else:

        st.session_state.messages.append({
            "role": "assistant",
            "content": "Unexpected API response.",
        })



# ==========================================
# INITIALIZE FIRST CONVERSATION
# ==========================================

user_role = st.session_state.current_user["role"]

is_customer = user_role == "customer"

is_staff = user_role in {
    "support_agent",
    "shipping_agent",
    "finance_agent",
    "admin",
}

if not st.session_state.initialization_done:

    if is_customer:

        try:
            conversations = fetch_conversations()

            if conversations:
                open_conversation(conversations[0]["id"])

            else:
                conversation = create_new_conversation()

                st.session_state.conversation_id = conversation["id"]
                st.session_state.messages = []

                st.session_state.conversations = fetch_conversations()

        except requests.RequestException:
            st.error(
                "Unable to initialize conversations. "
                "Please check that the backend is running."
            )
            st.stop()

    st.session_state.initialization_done = True





# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🤖 Multi-Agent AI Support System")

    st.caption("Designed & Developed by Ali Mahmoud EL BAgoury")

    # Logout Button
    if st.button("Logout", use_container_width=True):
        logout_user()
        st.rerun()

    st.divider()

    if not check_api_health():
        st.error("Support system is currently unavailable.")
        st.stop()

    # Navigation based on user role

    if is_customer:

        navigation_pages = [
            "Chat",
            "Orders",
            "Returns",
        ]

    elif user_role == "support_agent":

        navigation_pages = [
            "Approvals",
            "Orders Management",
        ]

    elif user_role == "shipping_agent":

        navigation_pages = [
            "Shipping Management",
        ]

    elif user_role == "finance_agent":

        navigation_pages = [
            "Approvals",
            "Returns Review",
            "Refund Management",
        ]

    elif user_role == "admin":

        navigation_pages = [
            "Approvals",
            "Orders Management",
            "Shipping Management",
            "Returns Review",
            "Refund Management",
            "User Management",
            "Audit Logs",
        ]

    else:

        st.error("Your account role is not supported.")
        st.stop()

    selected_page = st.radio(
        "Navigation",
        navigation_pages,
        key="selected_page",
    )

    st.divider()

    # Customer conversations only

    if is_customer:

        st.subheader("Conversations")

        if st.button(
            "➕ New Conversation",
            use_container_width=True,
            type="primary",
        ):

            try:
                conversation = create_new_conversation()

                st.session_state.conversation_id = conversation["id"]
                st.session_state.messages = []
                st.session_state.pending_approval = None

                st.session_state.conversations = fetch_conversations()

                st.rerun()

            except requests.RequestException as error:
                st.error(f"Could not create conversation: {error}")

        st.divider()

        # Refresh conversation list
        try:
            st.session_state.conversations = fetch_conversations()

        except requests.RequestException:
            st.warning("Could not load conversation history.")

        for conversation in st.session_state.conversations:

            conversation_id = conversation["id"]
            title = conversation["title"]

            last_opened = conversation.get("last_opened_at", "")

            if last_opened:
                last_opened = last_opened.replace("T", " ")[:16]
            else:
                last_opened = "Unknown"

            is_active = (
                conversation_id == st.session_state.conversation_id
            )

            if st.button(
                f"{'📍 ' if is_active else '💬 '}{title}\n🕒 {last_opened}",
                key=f"conversation_{conversation_id}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):

                if not is_active:
                    try:
                        open_conversation(conversation_id)
                        st.rerun()

                    except requests.RequestException as error:
                        st.error(f"Could not open conversation: {error}")

    st.divider()

    st.caption("Powered by LangGraph, LangChain and Ollama")


# ==========================================
# APPROVALS PAGE
# ==========================================


if selected_page == "Approvals":

    st.title("Pending Approvals")

    try:

        approvals = fetch_approvals()

        user_role = st.session_state.current_user["role"]

        if user_role == "support_agent":

            approvals = [
                approval for approval in approvals
                if approval.get("action") == "cancel_order"
            ]

        elif user_role == "finance_agent":

            approvals = [
                approval for approval in approvals
                if approval.get("action") == "refund"
            ]

        if not approvals:

            st.info("There are no pending approvals.")

        else:

            st.write(f"Total Pending Approvals: {len(approvals)}")

            for approval in approvals:

                conversation_id = approval["conversation_id"]

                with st.container(border=True):

                    st.subheader("Approval Request")

                    st.write(
                        f"**Customer ID:** {approval.get('customer_id')}"
                    )

                    st.write(
                        f"**Action:** {approval.get('action', 'Unknown')}"
                    )

                    st.write(
                        f"**Details:** {approval.get('details', '')}"
                    )

                    st.write(
                        f"**Reason:** {approval.get('reason', '')}"
                    )

                    rejection_reason = st.text_input(
                        "Rejection reason",
                        key=f"approval_reason_{conversation_id}",
                    )

                    col1, col2 = st.columns(2)

                    with col1:

                        if st.button(
                            "Approve",
                            key=f"approve_{conversation_id}",
                            use_container_width=True,
                            type="primary",
                        ):

                            try:

                                submit_approval(
                                    conversation_id=conversation_id,
                                    approved=True,
                                )

                                st.rerun()

                            except requests.RequestException as error:

                                st.error(f"Approval failed: {error}")

                    with col2:

                        if st.button(
                            "Reject",
                            key=f"reject_{conversation_id}",
                            use_container_width=True,
                        ):

                            try:

                                submit_approval(
                                    conversation_id=conversation_id,
                                    approved=False,
                                    reason=rejection_reason,
                                )

                                st.rerun()

                            except requests.RequestException as error:

                                st.error(f"Rejection failed: {error}")

    except requests.RequestException as error:

        st.error(f"Could not load pending approvals: {error}")

    st.stop()




# ==========================================
# RETURNS REVIEW PAGE
# ==========================================

if selected_page == "Returns Review":

    st.title("Returns Review")

    try:

        returns = fetch_staff_returns()

        if not returns:

            st.info("There are no return requests.")

        else:

            st.write(f"Total Return Requests: {len(returns)}")

            for returned in returns:

                return_id = returned["return_id"]

                with st.container(border=True):

                    st.subheader(f"Return #{return_id}")

                    st.write(f"**Order ID:** {returned['order_id']}")
                    st.write(f"**Reason:** {returned['reason']}")
                    st.write(f"**Return Status:** {returned['status']}")
                    st.write(
                        f"**Refund Status:** {returned['refund_status']}"
                    )
                    st.write(
                        f"**Created At:** {returned['created_at']}"
                    )

                    if returned["status"] == "pending":

                        col1, col2 = st.columns(2)

                        with col1:

                            if st.button(
                                "Approve Return",
                                key=f"approve_return_{return_id}",
                                use_container_width=True,
                                type="primary",
                            ):

                                try:

                                    update_staff_return_status(
                                        return_id,
                                        "approved",
                                    )

                                    st.success(
                                        f"Return #{return_id} approved."
                                    )

                                    st.rerun()

                                except requests.RequestException as error:

                                    st.error(
                                        f"Approval failed: {error}"
                                    )

                        with col2:

                            if st.button(
                                "Reject Return",
                                key=f"reject_return_{return_id}",
                                use_container_width=True,
                            ):

                                try:

                                    update_staff_return_status(
                                        return_id,
                                        "rejected",
                                    )

                                    st.success(
                                        f"Return #{return_id} rejected."
                                    )

                                    st.rerun()

                                except requests.RequestException as error:

                                    st.error(
                                        f"Rejection failed: {error}"
                                    )

                    else:

                        st.info("This return has already been reviewed.")

    except requests.RequestException as error:

        st.error(f"Could not load return requests: {error}")

    st.stop()




# ==========================================
# ORDERS MANAGEMENT PAGE
# ==========================================

if selected_page == "Orders Management":

    st.title("Orders Management")

    order_transitions = {
        "pending": ["confirmed", "cancelled"],
        "confirmed": ["processing", "cancelled"],
        "processing": ["shipped", "cancelled"],
        "shipped": ["delivered"],
        "delivered": [],
        "cancelled": [],
    }

    try:

        orders = fetch_staff_orders()

        if not orders:

            st.info("There are no orders.")

        else:

            st.write(f"Total Orders: {len(orders)}")

            for order in orders:

                order_id = order["order_id"]
                current_status = order["status"].strip().lower()

                with st.container(border=True):

                    st.subheader(f"Order #{order_id}")

                    st.write(
                        f"**Customer:** {order.get('customer_name', 'Unknown')}"
                    )

                    st.write(
                        f"**Customer Email:** {order.get('customer_email', 'Unknown')}"
                    )

                    st.write(
                        f"**Order Date:** {order.get('order_date', 'Unknown')}"
                    )

                    st.write(
                        f"**Total Amount:** {order.get('total_amount', 0)}"
                    )

                    st.write(
                        f"**Current Status:** {current_status}"
                    )

                    st.write("**Order Items:**")

                    if order.get("items"):
                        st.table(order["items"])
                    else:
                        st.info("No items found.")

                    allowed_statuses = order_transitions.get(
                        current_status
                    )

                    if allowed_statuses is None:

                        st.warning(
                            f"Unknown order status: {current_status}"
                        )

                    elif not allowed_statuses:

                        st.info(
                            "This order cannot be updated further."
                        )

                    else:

                        new_status = st.selectbox(
                            "Update Order Status",
                            allowed_statuses,
                            key=f"order_status_{order_id}",
                        )

                        if st.button(
                            "Update Status",
                            key=f"update_order_{order_id}",
                            use_container_width=True,
                            type="primary",
                        ):

                            try:

                                update_staff_order_status(
                                    order_id,
                                    new_status,
                                )

                                st.success(
                                    f"Order #{order_id} updated to {new_status}."
                                )

                                st.rerun()

                            except requests.RequestException as error:

                                st.error(
                                    f"Order update failed: {error}"
                                )

    except requests.RequestException as error:

        st.error(f"Could not load orders: {error}")

    st.stop()



# ==========================================
# SHIPPING MANAGEMENT PAGE
# ==========================================

if selected_page == "Shipping Management":

    st.title("Shipping Management")

    shipment_transitions = {
        "preparing": ["shipped", "cancelled"],
        "pending": ["shipped", "cancelled"],
        "shipped": ["in_transit", "delayed", "delivered"],
        "in_transit": ["delayed", "delivered"],
        "delayed": ["in_transit", "delivered"],
        "delivered": [],
        "cancelled": [],
    }

    try:

        shipments = fetch_staff_shipments()

        if not shipments:

            st.info("There are no shipments.")

        else:

            st.write(f"Total Shipments: {len(shipments)}")

            for shipment in shipments:

                shipment_id = shipment["shipment_id"]
                current_status = shipment["status"].strip().lower()

                with st.container(border=True):

                    st.subheader(f"Shipment #{shipment_id}")

                    st.write(f"**Order ID:** {shipment['order_id']}")
                    st.write(f"**Customer:** {shipment.get('customer_name', 'Unknown')}")
                    st.write(f"**Tracking Number:** {shipment['tracking_number']}")
                    st.write(f"**Carrier:** {shipment['carrier']}")
                    st.write(f"**Estimated Delivery:** {shipment.get('estimated_delivery', 'Unknown')}")
                    st.write(f"**Current Status:** {current_status}")

                    allowed_statuses = shipment_transitions.get(current_status)

                    if allowed_statuses is None:

                        st.warning(f"Unknown shipment status: {current_status}")

                    elif not allowed_statuses:

                        st.info("This shipment cannot be updated further.")

                    else:

                        new_status = st.selectbox(
                            "Update Shipment Status",
                            allowed_statuses,
                            key=f"shipment_status_{shipment_id}",
                        )

                        if st.button(
                            "Update Status",
                            key=f"update_shipment_{shipment_id}",
                            use_container_width=True,
                            type="primary",
                        ):

                            try:

                                update_staff_shipment_status(
                                    shipment_id,
                                    new_status,
                                )

                                st.success(
                                    f"Shipment #{shipment_id} updated to {new_status}."
                                )

                                st.rerun()

                            except requests.RequestException as error:

                                st.error(f"Shipment update failed: {error}")

    except requests.RequestException as error:

        st.error(f"Could not load shipments: {error}")

    st.stop()



# ==========================================
# REFUND MANAGEMENT PAGE
# ==========================================

if selected_page == "Refund Management":

    st.title("Refund Management")

    refund_transitions = {
        "not_requested": ["pending"],
        "pending": ["processing", "rejected"],
        "processing": ["completed", "failed"],
        "failed": ["processing"],
        "rejected": [],
        "completed": [],
    }

    try:

        refunds = fetch_staff_refunds()

        if not refunds:

            st.info("There are no refunds.")

        else:

            st.write(f"Total Refunds: {len(refunds)}")

            for refund in refunds:

                return_id = refund["return_id"]
                current_status = refund["refund_status"].strip().lower()

                with st.container(border=True):

                    st.subheader(f"Refund for Return #{return_id}")

                    st.write(f"**Order ID:** {refund['order_id']}")
                    st.write(f"**Customer:** {refund.get('customer_name', 'Unknown')}")
                    st.write(f"**Return Reason:** {refund['reason']}")
                    st.write(f"**Return Status:** {refund['return_status']}")
                    st.write(f"**Refund Status:** {current_status}")
                    st.write(f"**Created At:** {refund['created_at']}")

                    allowed_statuses = refund_transitions.get(current_status)

                    if allowed_statuses is None:

                        st.warning(f"Unknown refund status: {current_status}")

                    elif not allowed_statuses:

                        st.info("This refund cannot be updated further.")

                    else:

                        new_status = st.selectbox(
                            "Update Refund Status",
                            allowed_statuses,
                            key=f"refund_status_{return_id}",
                        )

                        if st.button(
                            "Update Refund Status",
                            key=f"update_refund_{return_id}",
                            use_container_width=True,
                            type="primary",
                        ):

                            try:

                                update_staff_refund_status(
                                    return_id,
                                    new_status,
                                )

                                st.success(
                                    f"Refund #{return_id} updated to {new_status}."
                                )

                                st.rerun()

                            except requests.RequestException as error:

                                st.error(f"Refund update failed: {error}")

    except requests.RequestException as error:

        st.error(f"Could not load refunds: {error}")

    st.stop()



# ==========================================
# USER MANAGEMENT PAGE
# ==========================================

if selected_page == "User Management":

    st.title("User Management")

    staff_roles = [
        "support_agent",
        "shipping_agent",
        "finance_agent",
        "admin",
    ]

    # ==========================================
    # CREATE STAFF USER
    # ==========================================

    st.subheader("Create New Staff Account")

    with st.form("create_staff_user_form"):

        email = st.text_input("Email")

        password = st.text_input(
            "Password",
            type="password",
        )

        role = st.selectbox(
            "Staff Role",
            staff_roles,
        )

        create_submitted = st.form_submit_button(
            "Create Staff Account",
            use_container_width=True,
            type="primary",
        )

        if create_submitted:

            if not email.strip() or not password:

                st.error("Email and password are required.")

            else:

                try:

                    create_staff_user(
                        email.strip(),
                        password,
                        role,
                    )

                    st.success("Staff account created successfully.")

                    st.rerun()

                except requests.RequestException as error:

                    st.error(f"Could not create staff account: {error}")

    st.divider()

    # ==========================================
    # STAFF USERS LIST
    # ==========================================

    st.subheader("Staff Members")

    try:

        users = fetch_users(role="staff")

        if not users:

            st.info("There are no users.")

        else:

            st.write(f"Total Users: {len(users)}")

            current_user_id = st.session_state.current_user["id"]

            for user in users:

                user_id = user["id"]
                user_role = user["role"]
                user_email = user["email"]
                is_active = user["is_active"]

                is_current_user = user_id == current_user_id

                with st.container(border=True):

                    st.subheader(user_email)

                    st.write(f"**User ID:** {user_id}")
                    st.write(f"**Current Role:** {user_role}")

                    st.write(
                        f"**Account Status:** "
                        f"{'Active' if is_active else 'Inactive'}"
                    )

                    if is_current_user:

                        st.info("This is your current account. You cannot modify it here.")

                    else:

                        with st.form(f"update_user_form_{user_id}"):

                            selected_role = st.selectbox(
                                "Update Role",
                                staff_roles,
                                index=staff_roles.index(user_role)
                                if user_role in staff_roles else 0,
                                key=f"user_role_{user_id}",
                            )

                            selected_active = st.checkbox(
                                "Account Active",
                                value=is_active,
                                key=f"user_active_{user_id}",
                            )

                            update_submitted = st.form_submit_button(
                                "Save Changes",
                                use_container_width=True,
                            )

                            if update_submitted:

                                if (
                                    selected_role == user_role
                                    and selected_active == is_active
                                ):

                                    st.warning("No changes were made.")

                                else:

                                    try:

                                        update_user(
                                            user_id,
                                            role=selected_role,
                                            is_active=selected_active,
                                        )

                                        st.success(
                                            f"User {user_email} updated successfully."
                                        )

                                        st.rerun()

                                    except requests.RequestException as error:

                                        st.error(
                                            f"Could not update user: {error}"
                                        )

    except requests.RequestException as error:

        st.error(f"Could not load users: {error}")

    st.stop()




if selected_page == "Audit Logs":

    st.title("📋 Audit Logs")
    st.caption("Monitor and review all staff activities.")

    # =====================================
    # PAGINATION SETTINGS
    # =====================================

    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        limit = st.selectbox(
            "Records per page",
            [10, 25, 50, 100],
            index=2,
            key="audit_limit",
        )

    with col2:
        offset = st.number_input(
            "Offset",
            min_value=0,
            value=0,
            step=10,
            key="audit_offset",
        )

    with col3:
        st.write("")
        if st.button(
            "🔄 Refresh Logs",
            use_container_width=True,
        ):
            st.rerun()

    st.divider()

    try:

        audit_logs = fetch_audit_logs(
            limit=limit,
            offset=offset,
        )

        if not audit_logs:

            st.info("No audit logs found.")

        else:

            # =====================================
            # SUMMARY
            # =====================================

            total_records = len(audit_logs)

            unique_actors = len({
                log.get("actor_email")
                for log in audit_logs
                if log.get("actor_email")
            })

            unique_actions = len({
                log.get("action")
                for log in audit_logs
                if log.get("action")
            })

            col1, col2, col3 = st.columns(3)

            col1.metric("Records Loaded", total_records)
            col2.metric("Staff Members", unique_actors)
            col3.metric("Action Types", unique_actions)

            st.divider()

            # =====================================
            # SEARCH AND FILTERS
            # =====================================

            st.subheader("Search & Filters")

            search_col, role_col, action_col = st.columns(3)

            with search_col:
                search_query = st.text_input(
                    "Search",
                    placeholder="Email, action, entity ID...",
                    key="audit_search",
                ).strip().lower()

            roles = sorted({
                log.get("actor_role")
                for log in audit_logs
                if log.get("actor_role")
            })

            actions = sorted({
                log.get("action")
                for log in audit_logs
                if log.get("action")
            })

            with role_col:
                selected_role = st.selectbox(
                    "Staff Role",
                    ["All"] + roles,
                    key="audit_role_filter",
                )

            with action_col:
                selected_action = st.selectbox(
                    "Action",
                    ["All"] + actions,
                    key="audit_action_filter",
                )

            # Apply filters to loaded records

            filtered_logs = []

            for log in audit_logs:

                searchable_text = " ".join([
                    str(log.get("actor_email") or ""),
                    str(log.get("target_email") or ""),
                    str(log.get("action") or ""),
                    str(log.get("entity_type") or ""),
                    str(log.get("entity_id") or ""),
                ]).lower()

                if search_query and search_query not in searchable_text:
                    continue

                if (
                    selected_role != "All"
                    and log.get("actor_role") != selected_role
                ):
                    continue

                if (
                    selected_action != "All"
                    and log.get("action") != selected_action
                ):
                    continue

                filtered_logs.append(log)

            st.caption(
                f"Showing {len(filtered_logs)} of {total_records} loaded records."
            )

            st.divider()

            # =====================================
            # AUDIT RECORDS
            # =====================================

            if not filtered_logs:

                st.info("No records match your search or filters.")

            for log in filtered_logs:

                action = log.get("action", "Unknown")
                entity_type = log.get("entity_type", "Unknown")
                entity_id = log.get("entity_id") or "N/A"

                with st.container(border=True):

                    st.markdown(
                        f"### {action.replace('_', ' ').title()}"
                    )

                    st.caption(
                        f"{entity_type.title()} #{entity_id}"
                    )

                    # Actor and target information

                    col1, col2 = st.columns(2)

                    with col1:

                        st.markdown("**👤 Actor**")
                        st.write(
                            log.get("actor_email", "Unknown")
                        )

                        st.caption(
                            f"Role: {log.get('actor_role', 'Unknown')}"
                        )

                    with col2:

                        st.markdown("**🗂️ Affected Entity**")

                        if log.get("target_email"):

                            st.write(log["target_email"])

                        else:

                            st.write(
                                f"{entity_type.title()} #{entity_id}"
                            )

                        st.caption(
                            f"Entity ID: {entity_id}"
                        )

                    st.caption(
                        f"🕒 Date: {log.get('created_at', 'Unknown')}"
                    )

                    # Changes

                    old_value = log.get("old_value")
                    new_value = log.get("new_value")

                    if old_value is not None or new_value is not None:

                        
                        
                        with st.expander("View Changes"):

                            st.markdown("### 🔄 Changes")

                            old_col, new_col = st.columns(2)

                            with old_col:

                                st.markdown("**📥 Old Value**")

                                if old_value:
                                    for key, value in old_value.items():

                                        st.write(f"**{key.replace('_', ' ').title()}**")
                                        st.code(str(value))

                                else:
                                    st.caption("No previous values.")

                            with new_col:

                                st.markdown("**📤 New Value**")

                                if new_value:
                                    for key, value in new_value.items():

                                        st.write(f"**{key.replace('_', ' ').title()}**")
                                        st.code(str(value))

                                else:
                                    st.caption("No new values.")


    except requests.RequestException as error:

        st.error(f"Could not load audit logs: {error}")

    st.stop()



# ==========================================
# ORDERS PAGE
# ==========================================

if selected_page == "Orders":

    st.title("My Orders")

    try:

        orders = fetch_orders()

        if not orders:

            st.info("You don't have any orders yet.")

        else:

            selected_order = st.selectbox(
                "Select an order",
                orders,
                format_func=lambda order: (
                    f"Order #{order['order_id']} - "
                    f"{order['status']}"
                ),
            )

            if selected_order:

                order_id = selected_order["order_id"]

                order_data = fetch_order_details(order_id)

                if order_data:

                    st.subheader(f"Order #{order_id}")

                    st.write(
                        f"**Date:** {order_data['order_date']}"
                    )

                    st.write(
                        f"**Status:** {order_data['status']}"
                    )

                    st.write(
                        f"**Total:** {order_data['total_amount']}"
                    )

                    st.divider()

                    st.subheader("Order Items")

                    if order_data["items"]:
                        st.table(order_data["items"])
                    else:
                        st.info("No items found.")

                    st.subheader("Shipments")

                    if order_data["shipments"]:
                        st.table(order_data["shipments"])
                    else:
                        st.info("No shipment information available.")

                    st.subheader("Returns")

                    if order_data["returns"]:
                        st.table(order_data["returns"])
                    else:
                        st.info("No returns for this order.")

    except requests.RequestException as error:

        st.error(f"Could not load orders: {error}")

    st.stop()


# ==========================================
# RETURNS PAGE
# ==========================================

if selected_page == "Returns":

    st.title("My Returns")

    try:

        returns = fetch_returns()

        if not returns:

            st.info("You don't have any returns yet.")

        else:

            st.write(f"Total Returns: {len(returns)}")

            st.table(returns)

    except requests.RequestException as error:

        st.error(f"Could not load returns: {error}")

    st.stop()



# ==========================================
# MAIN HEADER
# ==========================================

st.title("Customer Support Assistant")

st.write("Hello! How can I help you today?")

st.divider()


# ==========================================
# CUSTOMER CHAT WITH AUTO REFRESH
# ==========================================

@st.fragment(run_every="5s")
def customer_chat():

    conversation_id = st.session_state.conversation_id

    # Refresh messages and approval status
    if conversation_id:

        try:
            response = requests.get(
                f"{CONVERSATIONS_ENDPOINT}/{conversation_id}/messages",
                headers=get_auth_headers(),
                timeout=10,
            )

            response.raise_for_status()

            data = response.json()

            st.session_state.messages = data.get("messages", [])

            st.session_state.pending_approval = data.get(
                "approval_request"
            )

        except requests.RequestException:
            st.warning("Unable to refresh conversation messages.")

    # Display chat history
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Pending approval status
    pending = st.session_state.pending_approval

    if pending:

        st.info(
            "You can continue once an authorized team member "
            "has reviewed your request."
        )

    # Chat input
    if st.session_state.pending_approval is None:

        question = st.chat_input(
            "Type your message here..."
        )

        if question:

            st.session_state.messages.append({
                "role": "user",
                "content": question,
            })

            try:

                with st.spinner("Assistant is thinking..."):

                    result = send_message(question)

                handle_api_response(result)

                st.session_state.conversations = fetch_conversations()

                st.rerun()

            except requests.RequestException as error:

                st.error(
                    f"Could not connect to the backend: {error}"
                )

    else:

        st.info(
            "Please approve or reject the pending action "
            "before sending another message."
        )


customer_chat()
