import duckdb, re
con=duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
out=['# Answer table','']
for block in re.split(r'(?=^-- Q)',open('sql/02_questions.sql').read(),flags=re.M):
    if not block.strip(): continue
    q=block.split('\n')[0][3:].split()[0]; df=con.execute(block).df()
    out+=[f'## {q}','```',df.to_string(index=False),'```','```sql',block.strip(),'```','']
    print(q);print(df.to_string(index=False))
open('outputs/answers.md','w').write('\n'.join(out))
con.execute("COPY fact TO 'data/fact.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY store_nights TO 'data/store_nights.parquet' (FORMAT parquet)")
def q(s): print(con.execute(s).df().to_string(index=False))
q("SELECT (SELECT count(*) FROM raw) raw,(SELECT count(*) FROM dedup) dedup,(SELECT count(*) FROM clean) clean,(SELECT count(*) FROM dedup WHERE is_test) test,(SELECT count(*) FROM orders) delivered,(SELECT count(*) FROM clean WHERE status='REFUNDED') ref,(SELECT count(*) FROM clean WHERE status='CANCELLED') canc,(SELECT count(*) FROM store_nights) sn,(SELECT count(*) FROM store_nights WHERE n=0) empty")
