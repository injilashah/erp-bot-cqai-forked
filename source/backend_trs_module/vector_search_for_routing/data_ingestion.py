
from preprocess import PreprocessDataFrame
from database.connection import init_pinecone_index
import pandas as pd

def batch_upsert(index, records, batch_size=50):
    """
    Upserts in batches.
    batch_size <= 50 for integrated embedding indexes
    """
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        index.upsert_records(namespace="__default__", records=batch)
        print(f"Upserted batch {i // batch_size + 1} ({len(batch)} records)")

print("##### Ready to ingest #####")
i=input("Do you want to delete existing index data?\n Press Y for YES\n Press N for NO\n")
j=input("Are you sure? This action cannot be undone.\n Press Y or N to confirm\n")
if j.lower()=='':
        
        index_name="common-employee-queries"
        index = init_pinecone_index(index_name)
        index.delete(delete_all=True,namespace="__default__")
        print("Existing index data deleted.")
else:
      print("Proceeding without deleting existing index data.")

df = pd.read_csv("erp-bot/source/backend_trs_module/src/vector_search_for_routing/common_employee_queries.csv")
preprocessor = PreprocessDataFrame(df)
df_preprocessed= preprocessor.run_preprocessing()
records = [
    {
        "id": str(row["id"]),
        "query": row["query"],          # Text field mapped in your index
        "department": row["department"]
    }
    for _, row in df_preprocessed.iterrows()
]

index_name="common-employee-queries"
index = init_pinecone_index(index_name)
batch_upsert(index, records, batch_size=50)

print("Data upserted successfully!")