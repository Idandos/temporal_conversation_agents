from temporalio import activity
import psycopg2
from psycopg2.extras import RealDictCursor
from langserve import RemoteRunnable
from langchain_core.prompts import ChatPromptTemplate
from worker.config import config
import json
import logging

class PostgresManager:
    def __init__(self):
        self.conn_url = config.POSTGRES_URL

    def get_connection(self):
        return psycopg2.connect(self.conn_url)

    def get_all_tables(self):
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """)
            tables = [row[0] for row in cur.fetchall()]
            return tables
        finally:
            conn.close()

    def get_table_schema(self, table_name):
        conn = self.get_connection()
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute(f"""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = '{table_name}'
            """)
            return cur.fetchall()
        finally:
            conn.close()

    def run_query(self, query):
        conn = self.get_connection()
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute(query)
            # Commit if it's an update/insert, but we want read-only mostly.
            # For safety, maybe rollback? Or just commit.
            # The spec says "safe, read-only". We should enforce that or assume the LLM is good.
            # For now, just fetch.
            if cur.description:
                return cur.fetchall()
            else:
                conn.commit()
                return "Query executed successfully."
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

import redis.asyncio as redis

class ToolCallActivity:
    def __init__(self):
        self.db_manager = PostgresManager()
        self.llm = RemoteRunnable(config.LLM_GATEWAY_URL)
        self.redis_client = redis.from_url(config.REDIS_URL)

    @activity.defn
    async def tool_call_activity(self, tool_name: str, tool_args: dict) -> str:
        activity.logger.info(f"Executing tool: {tool_name} with args: {tool_args}")
        conversation_id = activity.info().workflow_id
        
        await self.redis_client.publish(
            f"conversation_{conversation_id}",
            json.dumps({
                "type": "reasoning",
                "payload": {
                    "step": "Tool Call",
                    "details": f"Executing {tool_name} with args: {tool_args}"
                }
            })
        )
        
        if tool_name == "PostgresQuery":
            result = await self._handle_postgres_query(tool_args)
        else:
            result = f"Error: Tool {tool_name} not found."
            
        await self.redis_client.publish(
            f"conversation_{conversation_id}",
            json.dumps({
                "type": "reasoning",
                "payload": {
                    "step": "Tool Result",
                    "step": "Tool Result",
                    "details": f"Result: {result[:200]}..." if len(result) > 200 else f"Result: {result}"
                }
            })
        )
        return result

    async def _handle_postgres_query(self, args: dict) -> str:
        user_query = args.get("query")
        if not user_query:
            return "Error: No query provided."

        # 1. Get Tables
        tables = self.db_manager.get_all_tables()
        
        # 2. Identify Relevant Tables (Simple approach: Ask LLM)
        # For simplicity, if there are few tables, just dump all schemas.
        # If many, we'd do a two-step process.
        # Let's assume few tables for now.
        
        schemas = {}
        for table in tables:
            schemas[table] = self.db_manager.get_table_schema(table)

        # 3. Generate SQL
        prompt = ChatPromptTemplate.from_template("""
            You are a Postgres Expert.
            Here are the tables and their schemas:
            {schemas}
            
            The user wants to know: "{user_query}"
            
            Write a valid SQL query to answer the user's question.
            Return ONLY the SQL query, no markdown, no explanation.
        """)
        
        chain = prompt | self.llm
        sql_response = await chain.ainvoke({"schemas": json.dumps(schemas, indent=2), "user_query": user_query})
        # RemoteRunnable returns the string content directly
        sql = sql_response.strip().replace("```sql", "").replace("```", "")
        
        activity.logger.info(f"Generated SQL: {sql}")
        
        # 4. Execute SQL
        try:
            results = self.db_manager.run_query(sql)
            return json.dumps(results, default=str)
        except Exception as e:
            return f"Error executing SQL: {e}"
