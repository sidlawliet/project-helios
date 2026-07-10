import sqlite3

conn = sqlite3.connect("backend/helios.db")
cursor = conn.cursor()

try:
    cursor.execute("SELECT id, name, url, status, error_message FROM repositories ORDER BY created_at DESC;")
    print("Repositories:")
    for r in cursor.fetchall():
        print(r)
        
    cursor.execute("SELECT id, repository_id, status, result_summary, error_message FROM analyses ORDER BY created_at DESC;")
    print("\nAnalyses:")
    for a in cursor.fetchall():
        print(a)
        
    cursor.execute("SELECT id, analysis_id, role, status, error_message FROM agent_runs ORDER BY started_at DESC LIMIT 10;")
    print("\nAgent Runs:")
    for ar in cursor.fetchall():
        print(ar)
except Exception as e:
    print("Error:", e)
finally:
    conn.close()
