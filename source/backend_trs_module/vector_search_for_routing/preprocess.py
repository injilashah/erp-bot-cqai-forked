import re
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class PreprocessDataFrame:
    """Preprocessing queries: removing extra spaces, punctuation, filler phrases, followed by deduplication."""

    def __init__(self, dataset: pd.DataFrame):
        self.df = dataset
        
    @staticmethod
    def clean_text(text:str):
        text = str(text).lower().strip()

        # Remove filler phrases
        fillers = [
            r'please check\.?',
            r'can someone look into this\?',
            r'happens every other day now\.?',
            r'having trouble with\s+',
            r'need\s+',
            r'having\s+',
            r'please\s+',
            r'help me\s*',
            r'please assist\s*',
            r'i need\s+',
            r'i want\s+',
            r'i would like\s+',
            r'not able to\s+',
            r'unable to\s+',
            r'facing issue with\s+',
            r'issue with\s+',
            r'problem with\s+',
            r'trouble with\s+',
            r'how to\s+',
        ]

        for filler in fillers:
            text = re.sub(filler, '', text, flags=re.IGNORECASE)

        # Remove extra punctuation and spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    def deduplicate_dataset(self,similarity_threshold=0.85):
    
        # Create TF-IDF vectors
        vectorizer = TfidfVectorizer(max_features=500)
        tfidf_matrix = vectorizer.fit_transform(self.df['query'])
        print(tfidf_matrix)
        # Compute similarity
        similarity_matrix = cosine_similarity(tfidf_matrix)

        # Keep only one from each cluster
        keep_indices = []
        removed_indices = set()

        for i in range(len(self.df)):
            if i in removed_indices:
                continue
            keep_indices.append(i)

            # Mark similar queries for removal
            similar = np.where(similarity_matrix[i] > similarity_threshold)[0]
            for j in similar:
                if j != i and j not in removed_indices:
                    removed_indices.add(j)

        return self.df.iloc[keep_indices].reset_index(drop=True)

    def run_preprocessing(self):
    
        self.df['query'] = self.df['query'].apply(self.clean_text)

        df_preprocessed = self.deduplicate_dataset(similarity_threshold=0.85)

        print(f"Before deduplication: {len(self.df)} samples")
        print(f"After deduplication: {len(df_preprocessed)} samples")
        print(f"Removed: {len(self.df) - len(df_preprocessed)} duplicates ({(len(self.df) - len(df_preprocessed))/len(self.df)*100:.1f}%)")

        return df_preprocessed


   
    