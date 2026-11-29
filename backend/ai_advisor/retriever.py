import math
from typing import List, Dict, Any

class TFIDFRetriever:
    """
    High-fidelity TF-IDF and Cosine Similarity semantic search retriever.
    Operates dynamically in standard Python memory libraries to guarantee
    absolute stability in closed systems, sandboxes, and production containers.
    """

    QUERY_STOPWORDS = {
        "a", "an", "the", "about", "and", "are", "at", "be", "by", "can", "do",
        "for", "from", "give", "how", "in", "is", "it", "me", "of", "on", "or",
        "please", "show", "tell", "that", "this", "to", "us", "was", "what",
        "when", "where", "which", "who", "why", "with",
    }
    
    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """Convert text into cleaned, lowercase alphanumeric tokens."""
        words = []
        for word in text.lower().split():
            clean = "".join(c for c in word if c.isalnum())
            if clean:
                words.append(clean)
        return words

    @classmethod
    def retrieve(cls, query: str, documents: List[Dict[str, Any]], top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Calculates cosine similarity vectors between a query and a set of documents.
        Returns the top-K most relevant chunks with computed relevance ratings.
        """
        if not documents:
            return []

        # Tokenize documents and query (filter filler query stopwords unless query contains only stopwords)
        tokenized_docs = [cls._tokenize(doc["text"]) for doc in documents]
        raw_query_tokens = cls._tokenize(query)
        filtered_tokens = [t for t in raw_query_tokens if t not in cls.QUERY_STOPWORDS]
        tokenized_query = filtered_tokens if filtered_tokens else raw_query_tokens

        # Build vocabulary from document corpus
        vocab = set()
        for doc in tokenized_docs:
            vocab.update(doc)
        
        # If vocabulary is empty or query has no overlapping words, return default top-K
        if not vocab or not tokenized_query:
            return [{**doc, "relevance_score": 0.0} for doc in documents[:top_k]]

        N = len(documents)
        df = {}
        for term in vocab:
            count = sum(1 for doc in tokenized_docs if term in doc)
            df[term] = count

        # Compute smoothed Inverse Document Frequencies (IDF)
        idf = {}
        for term, count in df.items():
            idf[term] = math.log((1.0 + N) / (1.0 + count)) + 1.0

        # Calculate TF-IDF vectors for documents
        doc_vectors = []
        for doc in tokenized_docs:
            vector = {}
            for term in doc:
                tf = doc.count(term)
                vector[term] = tf * idf.get(term, 0.0)
            doc_vectors.append(vector)

        # Calculate TF-IDF vector for query
        query_vector = {}
        for term in tokenized_query:
            if term in idf:
                tf = tokenized_query.count(term)
                query_vector[term] = tf * idf[term]

        # Calculate Cosine Similarities between query and documents
        results = []
        for idx, doc_vec in enumerate(doc_vectors):
            # Dot product
            dot_product = sum(query_vector.get(term, 0.0) * doc_vec.get(term, 0.0) for term in query_vector)
            
            # Euclidean norms
            query_norm = math.sqrt(sum(val ** 2 for val in query_vector.values()))
            doc_norm = math.sqrt(sum(val ** 2 for val in doc_vec.values()))

            similarity = 0.0
            if query_norm > 0.0 and doc_norm > 0.0:
                similarity = dot_product / (query_norm * doc_norm)

            # Convert to a 0.0 to 100.0 percentage score
            relevance_pct = round(similarity * 100.0, 1)

            results.append({
                "text": documents[idx]["text"],
                "metadata": documents[idx]["metadata"],
                "relevance_score": relevance_pct
            })

        # Sort documents by score in descending order
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        return results[:top_k]
