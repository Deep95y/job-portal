import re
import json
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

try:
    import PyPDF2
    import docx
    from docx import Document
except ImportError:
    PyPDF2 = None
    docx = None

try:
    import spacy
    from spacy import displacy
except ImportError:
    spacy = None

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize
    from nltk.stem import WordNetLemmatizer
except ImportError:
    nltk = None

from django.conf import settings

logger = logging.getLogger(__name__)


class ResumeParser:
    """
    Resume parser for extracting text and skills from various file formats
    """
    
    def __init__(self):
        self.supported_formats = ['.pdf', '.docx', '.doc', '.txt']
        self.skill_keywords = self._load_skill_keywords()
        self.experience_patterns = self._load_experience_patterns()
        
        # Initialize NLP models if available
        self.nlp = None
        self.lemmatizer = None
        self.stop_words = set()
        
        self._initialize_nlp()
    
    def _initialize_nlp(self):
        """Initialize NLP models and tools"""
        try:
            if spacy:
                # Try to load English model
                try:
                    self.nlp = spacy.load("en_core_web_sm")
                except OSError:
                    logger.warning("spaCy English model not found. Install with: python -m spacy download en_core_web_sm")
            
            if nltk:
                try:
                    nltk.data.find('tokenizers/punkt')
                    nltk.data.find('corpora/stopwords')
                    nltk.data.find('corpora/wordnet')
                except LookupError:
                    logger.warning("NLTK data not found. Downloading required data...")
                    nltk.download('punkt', quiet=True)
                    nltk.download('stopwords', quiet=True)
                    nltk.download('wordnet', quiet=True)
                
                self.lemmatizer = WordNetLemmatizer()
                self.stop_words = set(stopwords.words('english'))
                
        except Exception as e:
            logger.error(f"Error initializing NLP tools: {e}")
    
    def _load_skill_keywords(self) -> Dict[str, List[str]]:
        """Load skill keywords for extraction"""
        return {
            'programming': [
                'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
                'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql', 'html', 'css', 'react', 'angular',
                'vue', 'node.js', 'django', 'flask', 'spring', 'laravel', 'express', 'rails'
            ],
            'databases': [
                'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'oracle', 'sqlite',
                'cassandra', 'dynamodb', 'neo4j', 'firebase'
            ],
            'cloud': [
                'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'jenkins', 'gitlab',
                'github actions', 'ci/cd', 'microservices', 'serverless'
            ],
            'tools': [
                'git', 'jira', 'confluence', 'slack', 'trello', 'asana', 'figma', 'sketch',
                'photoshop', 'illustrator', 'tableau', 'power bi', 'excel'
            ],
            'frameworks': [
                'react', 'angular', 'vue', 'django', 'flask', 'spring', 'laravel', 'express',
                'rails', 'asp.net', 'tensorflow', 'pytorch', 'scikit-learn', 'pandas', 'numpy'
            ]
        }
    
    def _load_experience_patterns(self) -> List[str]:
        """Load patterns for extracting work experience"""
        return [
            r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
            r'(\d+)\+?\s*years?\s*in\s*(?:the\s*)?(?:field|industry)',
            r'(\d+)\+?\s*years?\s*working\s*with',
            r'(\d+)\+?\s*years?\s*of\s*(?:professional\s*)?experience',
            r'(\d+)\+?\s*years?\s*in\s*(?:software\s*)?development',
        ]
    
    def parse_resume(self, file_path: str) -> Dict[str, Any]:
        """
        Parse resume file and extract information
        """
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            if file_path.suffix.lower() not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_path.suffix}")
            
            # Extract text based on file type
            text = self._extract_text(file_path)
            
            if not text.strip():
                raise ValueError("No text content found in the file")
            
            # Extract information from text
            extracted_data = {
                'raw_text': text,
                'skills': self._extract_skills(text),
                'experience_years': self._extract_experience_years(text),
                'education': self._extract_education(text),
                'contact_info': self._extract_contact_info(text),
                'work_experience': self._extract_work_experience(text),
                'summary': self._extract_summary(text),
                'file_type': file_path.suffix.lower(),
                'file_size': file_path.stat().st_size
            }
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error parsing resume {file_path}: {e}")
            raise
    
    def _extract_text(self, file_path: Path) -> str:
        """Extract text from different file formats"""
        suffix = file_path.suffix.lower()
        
        if suffix == '.pdf':
            return self._extract_from_pdf(file_path)
        elif suffix in ['.docx', '.doc']:
            return self._extract_from_docx(file_path)
        elif suffix == '.txt':
            return self._extract_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")
    
    def _extract_from_pdf(self, file_path: Path) -> str:
        """Extract text from PDF file"""
        if not PyPDF2:
            raise ImportError("PyPDF2 is required for PDF parsing. Install with: pip install PyPDF2")
        
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
        
        return text
    
    def _extract_from_docx(self, file_path: Path) -> str:
        """Extract text from DOCX file"""
        if not docx:
            raise ImportError("python-docx is required for DOCX parsing. Install with: pip install python-docx")
        
        try:
            doc = Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {e}")
            raise
        
        return text
    
    def _extract_from_txt(self, file_path: Path) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, 'r', encoding='latin-1') as file:
                return file.read()
    
    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills from resume text"""
        skills = set()
        text_lower = text.lower()
        
        # Extract skills using keyword matching
        for category, skill_list in self.skill_keywords.items():
            for skill in skill_list:
                if skill.lower() in text_lower:
                    skills.add(skill.lower())
        
        # Use NLP for more advanced skill extraction
        if self.nlp:
            skills.update(self._extract_skills_with_nlp(text))
        
        return list(skills)
    
    def _extract_skills_with_nlp(self, text: str) -> List[str]:
        """Extract skills using NLP"""
        skills = set()
        
        try:
            doc = self.nlp(text)
            
            # Extract noun phrases that might be skills
            for chunk in doc.noun_chunks:
                if len(chunk.text.split()) <= 3:  # Short phrases only
                    text_lower = chunk.text.lower()
                    # Check if it contains skill-related keywords
                    if any(keyword in text_lower for keyword in ['programming', 'language', 'framework', 'tool', 'technology']):
                        skills.add(chunk.text.lower())
            
            # Extract entities that might be technologies
            for ent in doc.ents:
                if ent.label_ in ['ORG', 'PRODUCT'] and len(ent.text) <= 20:
                    skills.add(ent.text.lower())
                    
        except Exception as e:
            logger.error(f"Error in NLP skill extraction: {e}")
        
        return list(skills)
    
    def _extract_experience_years(self, text: str) -> Optional[int]:
        """Extract years of experience from text"""
        text_lower = text.lower()
        
        for pattern in self.experience_patterns:
            match = re.search(pattern, text_lower)
            if match:
                try:
                    years = int(match.group(1))
                    return years
                except (ValueError, IndexError):
                    continue
        
        return None
    
    def _extract_education(self, text: str) -> List[Dict[str, str]]:
        """Extract education information"""
        education = []
        
        # Common degree patterns
        degree_patterns = [
            r'(bachelor|b\.?s\.?|b\.?a\.?|master|m\.?s\.?|m\.?a\.?|phd|doctorate|associate|a\.?a\.?)\s*(?:degree|in|of)?\s*([^,\n]+)',
            r'(university|college|institute|school)\s*([^,\n]+)',
        ]
        
        for pattern in degree_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                education.append({
                    'degree': match.group(1) if match.groups() else '',
                    'institution': match.group(2) if len(match.groups()) > 1 else match.group(1)
                })
        
        return education
    
    def _extract_contact_info(self, text: str) -> Dict[str, str]:
        """Extract contact information"""
        contact_info = {}
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, text)
        if email_match:
            contact_info['email'] = email_match.group()
        
        # Phone pattern
        phone_pattern = r'(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})'
        phone_match = re.search(phone_pattern, text)
        if phone_match:
            contact_info['phone'] = phone_match.group()
        
        # LinkedIn pattern
        linkedin_pattern = r'linkedin\.com/in/[\w-]+'
        linkedin_match = re.search(linkedin_pattern, text, re.IGNORECASE)
        if linkedin_match:
            contact_info['linkedin'] = linkedin_match.group()
        
        return contact_info
    
    def _extract_work_experience(self, text: str) -> List[Dict[str, str]]:
        """Extract work experience information"""
        experience = []
        
        # Simple pattern for job titles and companies
        # This is a basic implementation - could be enhanced with more sophisticated NLP
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            if len(line) > 10 and len(line) < 100:  # Reasonable length for job titles
                # Look for patterns that might indicate job titles
                if any(keyword in line.lower() for keyword in ['developer', 'engineer', 'manager', 'analyst', 'specialist', 'coordinator']):
                    experience.append({
                        'title': line,
                        'company': lines[i-1] if i > 0 and len(lines[i-1]) < 50 else '',
                        'description': ''
                    })
        
        return experience
    
    def _extract_summary(self, text: str) -> str:
        """Extract professional summary or objective"""
        # Look for common summary keywords
        summary_keywords = ['summary', 'objective', 'profile', 'about', 'overview']
        
        lines = text.split('\n')
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            if any(keyword in line_lower for keyword in summary_keywords):
                # Return the next few lines as summary
                summary_lines = []
                for j in range(i+1, min(i+4, len(lines))):
                    if lines[j].strip():
                        summary_lines.append(lines[j].strip())
                return ' '.join(summary_lines)
        
        # If no explicit summary found, return first few lines
        return ' '.join([line.strip() for line in lines[:3] if line.strip()])
    
    def get_skill_categories(self, skills: List[str]) -> Dict[str, List[str]]:
        """Categorize skills by type"""
        categorized = {category: [] for category in self.skill_keywords.keys()}
        categorized['other'] = []
        
        for skill in skills:
            skill_lower = skill.lower()
            categorized_flag = False
            
            for category, skill_list in self.skill_keywords.items():
                if skill_lower in [s.lower() for s in skill_list]:
                    categorized[category].append(skill)
                    categorized_flag = True
                    break
            
            if not categorized_flag:
                categorized['other'].append(skill)
        
        return categorized
