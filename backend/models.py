# models.py
from typing import List, Dict
import pandas as pd
from sentence_transformers import SentenceTransformer, util
from transformers import pipeline
import numpy as np
import os

ROOT = os.path.dirname(__file__)

class Verifier:
    def __init__(self, fact_csv=os.path.join(ROOT, "fact_checks.csv")):
        # lightweight models - choose smaller models if resource constrained
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')  # fast
        self.zero_shot = pipeline('zero-shot-classification', model='facebook/bart-large-mnli')
        # load small fact-check database
        self.fact_df = pd.read_csv(fact_csv)
        # precompute embeddings for fact claims
        self.fact_claims = self.fact_df['claim'].tolist()
        self.fact_embeddings = self.embedder.encode(self.fact_claims, convert_to_tensor=True)

        # domain reputation lists (simple)
        self.white_list = ['nytimes.com', 'bbc.com', 'thehindu.com', 'cnn.com']
        self.black_list = ['example-fake-site.com']

    def verify(self, title: str, body: str, url: str = None) -> Dict:
        text = (title + "\n\n" + body)[:5000]  # limit size
        # 1) similarity against fact-check DB
        emb = self.embedder.encode(text, convert_to_tensor=True)
        cos_scores = util.cos_sim(emb, self.fact_embeddings)[0]  # tensor
        topk = np.argsort(-cos_scores.cpu().numpy())[:5]
        matched = []
        for idx in topk:
            sim = float(cos_scores[idx].cpu().numpy())
            if sim > 0.45:  # threshold
                row = self.fact_df.iloc[idx]
                matched.append({
                    'claim': row['claim'],
                    'label': row['label'],
                    'source': row.get('source', ''),
                    'similarity': sim
                })
        # 2) zero-shot classification to produce tentative label
        labels = ["true", "false", "unverified", "mixed"]
        zs = self.zero_shot(text, candidate_labels=labels, multi_label=False)
        label = zs['labels'][0]
        score = float(zs['scores'][0])

        # 3) simple domain heuristic
        domain_flag = None
        if url:
            for d in self.white_list:
                if d in url:
                    domain_flag = 'trusted'
            for d in self.black_list:
                if d in url:
                    domain_flag = 'blacklisted'

        # 4) final decision combining heuristics
        final_label = label
        final_score = score
        explanation_parts = []
        if matched:
            # if matched fact-check labeled 'false' and similarity high => mark false
            top_match = matched[0]
            explanation_parts.append(f"Found similar past fact-check: '{top_match['claim']}' labeled {top_match['label']} (sim {top_match['similarity']:.2f}).")
            if top_match['label'].lower() in ['false', 'misleading'] and top_match['similarity'] > 0.6:
                final_label = 'false'
                final_score = max(final_score, top_match['similarity'])
        # domain flag influence
        if domain_flag == 'trusted' and final_label == 'false':
            explanation_parts.append("Source domain appears on a trusted list; use caution before concluding false.")
        if domain_flag == 'blacklisted':
            final_label = 'false'
            explanation_parts.append("Source is blacklisted for low reputation.")
        if final_label == label:
            explanation_parts.append(f"Zero-shot classifier suggests '{label}' with score {score:.2f}.")

        explanation = " ".join(explanation_parts)
        return {
            "label": final_label,
            "score": final_score,
            "explanation": explanation,
            "matched_claims": matched
        }
