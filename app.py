

from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st

from database.connection import db_connection, get_db_config
from database.schema import fetch_public_schema, format_schema_context
from llm.gemini_client import get_gemini_client, get_gemini_model
from llm.response_generator import generate_natural_language_response
from llm.sql_generator import generate_sql
from services.query_executor import execute_sql

load_dotenv()

st.set_page_config(page_title="PostgreSQL CRUD App", page_icon="🗄️", layout="wide")


def fetch_users(config: dict) -> list[dict]:
    """Return all rows from the users table ordered by id."""
    with db_connection(config) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, name, email, role, created_at FROM users ORDER BY id ASC;"
            )
            return list(cur.fetchall())


def create_user(config: dict, name: str, email: str, role: str) -> None:
    """Insert a new user row."""
    with db_connection(config) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (name, email, role) VALUES (%s, %s, %s);",
                (name.strip(), email.strip(), role.strip()),
            )
        conn.commit()


def update_user(config: dict, user_id: int, name: str, email: str, role: str) -> None:
    """Update an existing user row by id."""
    with db_connection(config) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET name = %s, email = %s, role = %s WHERE id = %s;",
                (name.strip(), email.strip(), role.strip(), user_id),
            )
        conn.commit()


def delete_user(config: dict, user_id: int) -> None:
    """Delete a user row by id."""
    with db_connection(config) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id = %s;", (user_id,))
        conn.commit()


def _render_assistant_message_details(message: dict) -> None:
    """Render generated SQL, query results table, or error details for an assistant message."""
    if message.get("error"):
        st.error(message["error"])

    if message.get("sql"):
        with st.expander("Generated SQL"):
            st.code(message["sql"], language="sql")

    rows = message.get("rows")
    if rows is not None:
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        elif not message.get("error"):
            st.info("No matching records found (0 rows returned).")


def render_ai_sql_assistant(config: dict) -> None:
    """Render the Natural Language to SQL chatbot tab."""
    header_col, action_col = st.columns([5, 1])
    with header_col:
        st.subheader("AI SQL Assistant")
        st.caption(
            "Ask questions in plain English. Gemini generates PostgreSQL SQL, executes it, and summarizes the results."
        )
    with action_col:
        if st.button("Clear Chat", key="clear_sql_chat"):
            st.session_state.chat_history = []
            st.rerun()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            if message.get("content"):
                st.markdown(message["content"])
            if message["role"] == "assistant":
                _render_assistant_message_details(message)

    question = st.chat_input("Ask a question about your database...")
    if not question:
        return

    user_msg = {"role": "user", "content": question}
    st.session_state.chat_history.append(user_msg)
    with st.chat_message("user"):
        st.markdown(question)

    assistant_msg: dict = {"role": "assistant"}
    with st.chat_message("assistant"):
        generated_sql = None
        try:
            with st.spinner("Retrieving schema, generating SQL, and querying PostgreSQL..."):
                schema_rows = fetch_public_schema(config)
                schema_context = format_schema_context(schema_rows)
                client = get_gemini_client()
                model = get_gemini_model()

                generated_sql = generate_sql(
                    question, schema_context, client=client, model=model
                )
                query_result = execute_sql(config, generated_sql)
                rows = query_result["rows"]
                answer = generate_natural_language_response(
                    question, generated_sql, rows, client=client, model=model
                )

            assistant_msg["content"] = answer
            assistant_msg["sql"] = generated_sql
            assistant_msg["rows"] = rows
            st.markdown(answer)
            _render_assistant_message_details(assistant_msg)
        except psycopg2.Error as err:
            error_text = f"PostgreSQL execution error: {err}"
            assistant_msg["sql"] = generated_sql
            assistant_msg["error"] = error_text
            _render_assistant_message_details(assistant_msg)
        except Exception as err:
            error_text = f"Assistant error: {err}"
            assistant_msg["sql"] = generated_sql
            assistant_msg["error"] = error_text
            _render_assistant_message_details(assistant_msg)

    st.session_state.chat_history.append(assistant_msg)


def main() -> None:
    st.title("PostgreSQL CRUD Manager")
    st.caption("Create, Read, Update, and Delete records in the `users` table.")

    config = get_db_config()

    try:
        users = fetch_users(config)
    except psycopg2.Error as err:
        st.error(f"Could not query `users` table: {err}")
        st.info(
            "Verify your PostgreSQL credentials in `.env` and ensure the `users` table exists."
        )
        return

    tab_read, tab_create, tab_update, tab_delete, tab_assistant = st.tabs(
        ["Read", "Create", "Update", "Delete", "AI SQL Assistant"]
    )

    with tab_read:
        st.subheader("All Users")
        if users:
            st.dataframe(users, use_container_width=True, hide_index=True)
        else:
            st.info("No records found in `users`. Add one in the Create tab.")

    with tab_create:
        st.subheader("Add New User")
        with st.form("create_user_form", clear_on_submit=True):
            name = st.text_input("Name")
            email = st.text_input("Email")
            role = st.selectbox("Role", ["User", "Admin", "Editor", "Viewer"])
            submitted = st.form_submit_button("Create User")

        if submitted:
            if not name.strip() or not email.strip():
                st.warning("Name and Email are required.")
            else:
                try:
                    create_user(config, name, email, role)
                    st.success(f"Created user `{name.strip()}`.")
                    st.rerun()
                except psycopg2.Error as err:
                    st.error(f"Failed to create user: {err}")

    with tab_update:
        st.subheader("Update User")
        if not users:
            st.info("No users available to update.")
        else:
            user_options = {f"{u['id']} - {u['name']} ({u['email']})": u for u in users}
            selected_label = st.selectbox("Select user", list(user_options.keys()))
            selected_user = user_options[selected_label]

            roles = ["User", "Admin", "Editor", "Viewer"]
            default_role_idx = (
                roles.index(selected_user["role"])
                if selected_user["role"] in roles
                else 0
            )

            with st.form("update_user_form"):
                new_name = st.text_input("Name", value=selected_user["name"])
                new_email = st.text_input("Email", value=selected_user["email"])
                new_role = st.selectbox("Role", roles, index=default_role_idx)
                updated = st.form_submit_button("Save Changes")

            if updated:
                if not new_name.strip() or not new_email.strip():
                    st.warning("Name and Email are required.")
                else:
                    try:
                        update_user(
                            config, selected_user["id"], new_name, new_email, new_role
                        )
                        st.success(f"Updated user ID {selected_user['id']}.")
                        st.rerun()
                    except psycopg2.Error as err:
                        st.error(f"Failed to update user: {err}")

    with tab_delete:
        st.subheader("Delete User")
        if not users:
            st.info("No users available to delete.")
        else:
            del_options = {f"{u['id']} - {u['name']} ({u['email']})": u for u in users}
            del_label = st.selectbox(
                "Select user to delete", list(del_options.keys()), key="delete_select"
            )
            del_user = del_options[del_label]

            if st.button("Delete User", type="primary"):
                try:
                    delete_user(config, del_user["id"])
                    st.success(f"Deleted user ID {del_user['id']}.")
                    st.rerun()
                except psycopg2.Error as err:
                    st.error(f"Failed to delete user: {err}")

    with tab_assistant:
        render_ai_sql_assistant(config)


if __name__ == "__main__":
    main()
