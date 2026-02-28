from utils import model_setup2
from ragas import experiment
from ragas.metrics import (
    LLMContextPrecisionWithReference,
    LLMContextRecall,
    AnswerRelevancy,
    Faithfulness
)
from ragas.dataset_schema import SingleTurnSample
from dotenv import load_dotenv
load_dotenv()
from pathlib import Path
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from load_dataset import load_dataset
from rag_client import MyRAGClient

openai_llm = model_setup2()
llm = LangchainLLMWrapper(openai_llm)
#embeddings = LangchainEmbeddingsWrapper(openai_embeddings)

faithfulness_metric = Faithfulness(llm=llm)
"""relevancy_metric = AnswerRelevancy()
"""
context_precision_metric = LLMContextPrecisionWithReference(llm=llm)
context_recall_metric = LLMContextRecall(llm=llm)

rag_client = MyRAGClient()

@experiment() 
async def run_experiment(row):
    """
    Run evaluation experiment for each row
    """
    # Get response from your RAG system
    response = rag_client.query(row["user_input"])
    
    print(f"\n#### Processing question: {row['user_input'][:50]}... ####")
    print("#### Now calculating scores ####")
    
    # Create SingleTurnSample for Faithfulness
    """faithfulness_sample = SingleTurnSample(
        user_input=row["user_input"],
        response=response["answer"],
        retrieved_contexts=response["retrieved_chunks"]
    )
    faith_score = await faithfulness_metric.single_turn_ascore(faithfulness_sample)
    """
    # Create SingleTurnSample for Answer Relevancy
    """relevancy_sample = SingleTurnSample(
        user_input=row["question"],
        response=response["answer"]
    )
    relevancy_score = await relevancy_metric.single_turn_ascore(relevancy_sample)
    """
    # Create SingleTurnSample for Context Precision
    """context_precision_sample = SingleTurnSample(
        user_input=row["user_input"],
        retrieved_contexts=response["retrieved_chunks"],
        reference=row["reference"]
    )
    context_precision_score = await context_precision_metric.single_turn_ascore(context_precision_sample)
   """
    # Context Recall (if ground truth available)
    #llm_based
    """context_recall_sample = SingleTurnSample(
        user_input=row["user_input"],
        response=response["answer"],
        reference=row["reference"],
        retrieved_contexts=response["retrieved_chunks"],
        )"""
    context_recall_sample = SingleTurnSample(
        user_input=row["user_input"],
        response= response["answer"],
        reference=row["reference"],
        retrieved_contexts=response["retrieved_chunks"],
        )

    

    context_recall_score = await context_recall_metric.single_turn_ascore(context_recall_sample)
   
    #print(f"Faithfulness: {faith_score:.4f}")
    #print(f"Relevancy: {relevancy_score:.4f}")
    #print(f"Context Precision: {context_precision_score:.4f}")
    print(f"Context Recall: {context_recall_score:.4f}")
    
    return {
        **row,
        "response": response["answer"],
        "retrieved_chunks": str(response["retrieved_chunks"]),  # Convert to string for CSV
        #"faithfulness": faith_score,
        #"relevancy": float(relevancy_score),
        #"context_precision": context_precision_score,
        "context_recall": context_recall_score }


async def main():
    """
    Main function to run the evaluation experiment    
    """
    # Load your dataset
    dataset = load_dataset()
    print("Dataset loaded successfully")
    print(f"Total samples: {len(dataset)}")
    
    # Run experiment
    print("\n" + "="*60)
    print("Starting Ragas Evaluation Experiment")
    print("="*60) 
    
    experiment_results = await run_experiment.arun(dataset)
    
    print("\n" + "="*60)
    print("Experiment completed successfully!")
    print("="*60)
    
    # Save experiment results
    experiment_results.save()
    csv_path = Path(".") / "experiments" / f"{experiment_results.name}.csv"
    print(f"\nExperiment results saved to: {csv_path.resolve()}")
    
   
    # Calculate averages (if results are available)
    """try:
        import pandas as pd
        df = pd.read_csv(csv_path)
        
        if len(df) > 0:
            metrics = ['faithfulness', 'context_precision', 'context_recall']
            for metric in metrics:
                if metric in df.columns:
                    avg = df[metric].dropna().mean()
                    if not pd.isna(avg):
                        print(f"{metric.capitalize():.<30} {avg:.4f}")
        else:
            print("No data in results file")
    except Exception as e:
        print(f"Could not calculate summary statistics: {e}")
    
    print("="*60)"""
    
    return experiment_results



if __name__ == "__main__":
    import asyncio
    asyncio.run(main())