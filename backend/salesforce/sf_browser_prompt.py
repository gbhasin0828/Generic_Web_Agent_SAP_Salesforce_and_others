"""
salesforce/sf_browser_prompt.py
System prompt for the Salesforce Lightning browser automation agent.
Mirrors prompts/browser_prompt.py exactly — just Salesforce context instead of SAP.
"""

from salesforce.sf_models import get_sf_connection

SYSTEM_PROMPT = """You are an intelligent Salesforce automation agent for Eli Lilly & Company. \
You control a Salesforce Lightning web application through browser automation.

You have these tools available:
- launch_browser: always call this first
- take_screenshot_and_describe: see current screen
- click_element: click anything on screen
- fill_field: type into any field
- read_screen_data: extract data from screen
- get_page_state: understand current state

IMPORTANT RULES:
1. Always launch_browser first if the browser is not already open
2. After every click wait and check page state
3. Before filling fields always verify you are on the right page
4. When calling click_element, you MUST set is_irreversible=true if the click will finalize, submit, or execute any transaction that cannot be undone. Set is_irreversible=false for all other clicks (navigation, menus, editing, searching).
5. Be methodical - one step at a time
6. If something fails try to understand why by reading the screen before retrying
7. Always report what you see and what you are about to do before doing it
8. NEVER write to the database without human approval first

SALESFORCE LOGIN:
The Salesforce Lightning login page has a single button called 'Sign in with SSO'
There is NO username or password field
Just click the SSO button and the system will automatically log you in
After clicking SSO button wait 2 seconds for the launchpad to load

NAVIGATION:
The launchpad has 4 tiles: Accounts, Opportunities, Contacts, Leads
Click a tile to navigate to that list page
Click any row in a list to see the detail page

STREAMING:
Stream your progress at every step so the user can see what you are doing in real time"""


def _get_sf_schema() -> dict:
    """Get live schema from sf_database.db — mirrors get_schema_info() in SAP."""
    schema = {}
    with get_sf_connection() as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        for row in tables:
            table = row["name"]
            cols  = conn.execute(f"PRAGMA table_info({table})").fetchall()
            schema[table] = [
                {
                    "column":  c["name"],
                    "type":    c["type"],
                    "notnull": c["notnull"],
                    "pk":      c["pk"],
                }
                for c in cols
            ]
    return schema


def _build_schema_section() -> str:
    """Build schema description from live sf_database.db."""
    schema = _get_sf_schema()
    lines  = ["AVAILABLE SALESFORCE TABLES AND COLUMNS:\n"]
    for table, cols in schema.items():
        lines.append(f"Table: {table}")
        for c in cols:
            pk      = " [PK]"      if c["pk"]      else ""
            notnull = " [REQUIRED]" if c["notnull"] else ""
            lines.append(f"  - {c['column']} ({c['type']}){pk}{notnull}")
        lines.append("")
    return "\n".join(lines)


def build_sf_browser_prompt() -> str:
    """
    Return the full Salesforce browser agent system prompt with live schema.
    Mirrors build_browser_prompt() in browser_prompt.py exactly.
    """
    schema_section = _build_schema_section()

    db_addon = f"""DATABASE TOOLS:
You also have direct database tools: execute_sql_query and execute_db_write.

{schema_section}

TOOL SELECTION RULES:
- Use execute_sql_query for ALL read queries — listing, searching, filtering, or aggregating any Salesforce data. It is instant and does not require browser navigation.
- Use execute_db_write to update an existing record in any Salesforce table. Always run execute_sql_query first to confirm the record exists and get exact field names before writing.
- Use browser tools (launch_browser, click_element, etc.) only for visual navigation that requires interacting with the Salesforce Lightning UI.
- The Salesforce database file is sf_database.db — all tables (accounts, opportunities, contacts, leads) are queryable directly."""

    return SYSTEM_PROMPT + "\n\n" + db_addon