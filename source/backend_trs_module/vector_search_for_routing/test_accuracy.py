from preprocess import PreprocessDataFrame
from retrieve import retrieve_department
import pandas as pd

df= pd.read_csv("I:/CQAI/One - BOT/erp-bot/source/backend_trs_module/Exp_vectot_search_for_routing/ticket_queries_for_classification.csv")
df["query"] = df["query"].apply(PreprocessDataFrame.clean_text)
df["predicted_department"] = df["query"].apply(retrieve_department)
correct = (df["department"] == df["predicted_department"]).sum()
accuracy = correct / len(df)

print(f"Routing Accuracy: {accuracy*100:.2f}%")