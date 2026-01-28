from sentence_transformers import SentenceTransformer
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmbeddingEngine:
    """Enhanced embedding engine with multiple scoring methods for robust resume-job matching"""
    
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.tfidf = TfidfVectorizer(max_features=1000, stop_words='english')
        
        # Skill weights for technical matching
        self.skill_weights = {
            'high': ['python', 'java', 'javascript', 'react', 'node', 'aws', 'docker', 'kubernetes',
                     'machine learning', 'deep learning', 'tensorflow', 'pytorch', 'nlp', 'ai',
                     'sql', 'mongodb', 'postgresql', 'api', 'microservices', 'cloud'],
            'medium': ['git', 'linux', 'agile', 'scrum', 'rest', 'graphql', 'typescript', 'angular',
                       'vue', 'flask', 'django', 'fastapi', 'selenium', 'jenkins', 'ci/cd'],
            'low': ['communication', 'teamwork', 'problem-solving', 'analytical', 'leadership']
        }

    def get_embedding(self, text):
        """Generate semantic embedding for text"""
        if not text or len(text.strip()) < 10:
            logger.warning("Text too short for meaningful embedding")
            return np.zeros(384)  # Default dimension for MiniLM
        return self.model.encode(text)

    def compute_similarity(self, embedding1, embedding2):
        """Compute cosine similarity between two embeddings"""
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.dot(embedding1, embedding2) / (norm1 * norm2))

    def compute_tfidf_similarity(self, text1, text2):
        """Compute TF-IDF based similarity"""
        try:
            # Fit on both texts
            tfidf_matrix = self.tfidf.fit_transform([text1, text2])
            similarity = sklearn_cosine(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception as e:
            logger.error(f"TF-IDF similarity failed: {e}")
            return 0.0

    def extract_keywords(self, text):
        """Extract keywords from text"""
        if not text:
            return set()
        
        # Clean and tokenize
        text = text.lower()
        words = re.findall(r'\b[a-z][a-z0-9+#.]*\b', text)
        
        # Filter common stop words
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
                      'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
                      'would', 'could', 'should', 'may', 'might', 'must', 'shall',
                      'can', 'need', 'dare', 'ought', 'used', 'to', 'of', 'in',
                      'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through',
                      'during', 'before', 'after', 'above', 'below', 'between',
                      'under', 'again', 'further', 'then', 'once', 'here', 'there',
                      'when', 'where', 'why', 'how', 'all', 'each', 'few', 'more',
                      'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only',
                      'own', 'same', 'so', 'than', 'too', 'very', 'just', 'and', 'or',
                      'but', 'if', 'while', 'although', 'because', 'until', 'unless'}
        
        return {w for w in words if w not in stop_words and len(w) > 2}

    def compute_keyword_overlap(self, resume_text, job_text):
        """Compute weighted keyword overlap score"""
        resume_keywords = self.extract_keywords(resume_text)
        job_keywords = self.extract_keywords(job_text)
        
        if not job_keywords:
            return 0.0, []
        
        # Find common keywords
        common = resume_keywords.intersection(job_keywords)
        
        # Calculate weighted score
        score = 0.0
        matched_skills = []
        
        for keyword in common:
            if keyword in self.skill_weights['high'] or any(kw in keyword for kw in self.skill_weights['high']):
                score += 3.0
                matched_skills.append(f"✓ {keyword} (high impact)")
            elif keyword in self.skill_weights['medium'] or any(kw in keyword for kw in self.skill_weights['medium']):
                score += 2.0
                matched_skills.append(f"✓ {keyword} (medium impact)")
            else:
                score += 1.0
        
        # Normalize to 0-1 range
        max_possible = len(job_keywords) * 2  # Average weight
        normalized_score = min(score / max_possible, 1.0) if max_possible > 0 else 0.0
        
        return normalized_score, matched_skills

    def compute_comprehensive_match(self, resume_text, job_description):
        """
        Compute comprehensive match score using multiple methods:
        1. Semantic similarity (embeddings)
        2. TF-IDF similarity
        3. Keyword overlap with weights
        
        Returns combined score (0-100) and detailed breakdown
        """
        logger.info("Computing comprehensive match score...")
        
        # 1. Semantic Similarity (40% weight)
        resume_emb = self.get_embedding(resume_text)
        job_emb = self.get_embedding(job_description)
        semantic_score = self.compute_similarity(resume_emb, job_emb)
        logger.info(f"Semantic similarity: {semantic_score:.3f}")
        
        # 2. TF-IDF Similarity (30% weight)
        tfidf_score = self.compute_tfidf_similarity(resume_text, job_description)
        logger.info(f"TF-IDF similarity: {tfidf_score:.3f}")
        
        # 3. Keyword Overlap (30% weight)
        keyword_score, matched_skills = self.compute_keyword_overlap(resume_text, job_description)
        logger.info(f"Keyword overlap: {keyword_score:.3f} ({len(matched_skills)} skills matched)")
        
        # Combined weighted score
        combined_score = (
            semantic_score * 0.40 +
            tfidf_score * 0.30 +
            keyword_score * 0.30
        )
        
        # Scale to 0-100
        final_score = round(combined_score * 100, 1)
        
        # Generate explanations
        explanations = []
        if semantic_score > 0.7:
            explanations.append("Strong semantic match between resume and job description")
        elif semantic_score > 0.5:
            explanations.append("Moderate semantic relevance detected")
        else:
            explanations.append("Low semantic match - consider tailoring resume language")
        
        if matched_skills:
            explanations.append(f"Found {len(matched_skills)} matching skills/keywords")
            explanations.extend(matched_skills[:5])  # Top 5 matched skills
        
        if keyword_score < 0.3:
            explanations.append("Consider adding more keywords from the job description")
        
        return {
            'score': final_score,
            'breakdown': {
                'semantic': round(semantic_score * 100, 1),
                'tfidf': round(tfidf_score * 100, 1),
                'keywords': round(keyword_score * 100, 1)
            },
            'matched_skills': matched_skills,
            'explanations': explanations
        }
