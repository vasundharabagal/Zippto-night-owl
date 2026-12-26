"""Cleans the data and writes answers.md. Run: python run.py"""
import re
import duckdb

db = duckdb.connect()
db.execute(open("01_clean.sql").read())

def table(sql):
    """Run one query and return the result as a Markdown table."""
    cur = db.execute(sql)
    head = [c[0] for c in cur.description]
    rows = [head, ["---"] * len(head)] + [list(r) for r in cur.fetchall()]
    return "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in rows)

out = ["# Data quality", table("SELECT * FROM data_quality ORDER BY step"), "# The 12 questions"]
for block in re.split(r"(?m)^(?=-- Q\d+:)", open("02_questions.sql").read()):
    if not block.strip():
        continue
    title, sql = block.strip().split("\n", 1)
    out += ["## " + title.lstrip("- "), table(sql), "```sql\n" + sql.strip() + "\n```"]

open("answers.md", "w").write("\n\n".join(out) + "\n")
print("\n\n".join(x for x in out if not x.startswith("```")))
