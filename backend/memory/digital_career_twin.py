import json
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DigitalCareerTwin:
    """
    Digital Career Twin - A persistent cognitive representation of the user's professional profile.
    Stores long-term memory of skills, applications, outcomes, and preferences.
    Enables the system to reason, plan, and act on behalf of the user over time.
    """
    
    def __init__(self, user_id: str, storage_path: str = None):
        self.user_id = user_id
        self.storage_path = storage_path or os.path.join(
            os.path.dirname(__file__), "..", "data", "career_twins"
        )
        self.memory_file = os.path.join(self.storage_path, f"{user_id}_twin.json")
        
        # Initialize memory structure
        self.memory = {
            "user_id": user_id,
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "profile": {
                "name": "",
                "email": "",
                "current_role": "",
                "target_roles": [],
                "preferred_locations": [],
                "salary_expectations": {}
            },
            "skills": {
                "current": [],
                "developing": [],
                "target": []
            },
            "applications": [],
            "outcomes": {
                "total_applied": 0,
                "interviews": 0,
                "offers": 0,
                "rejections": 0
            },
            "preferences": {
                "remote_preference": "hybrid",
                "company_size": ["startup", "mid", "enterprise"],
                "industries": []
            },
            "insights": [],
            "career_goals": []
        }
        
        # Load existing data
        self._load()

    def _ensure_storage_dir(self):
        """Ensure storage directory exists"""
        if not os.path.exists(self.storage_path):
            os.makedirs(self.storage_path, exist_ok=True)
            logger.info(f"Created career twin storage at: {self.storage_path}")

    def _load(self):
        """Load existing memory from disk"""
        self._ensure_storage_dir()
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    stored = json.load(f)
                    # Merge with default structure (to handle schema updates)
                    self._deep_merge(self.memory, stored)
                    logger.info(f"Loaded career twin for user: {self.user_id}")
            except Exception as e:
                logger.error(f"Failed to load career twin: {e}")

    def _save(self):
        """Persist memory to disk"""
        self._ensure_storage_dir()
        self.memory["last_updated"] = datetime.now().isoformat()
        try:
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved career twin for user: {self.user_id}")
        except Exception as e:
            logger.error(f"Failed to save career twin: {e}")

    def _deep_merge(self, base: dict, update: dict):
        """Deep merge update into base, preferring update values"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def update_profile(self, profile_data: dict):
        """Update user profile information"""
        self.memory["profile"].update(profile_data)
        self._save()
        logger.info("Profile updated")

    def update_skills(self, skills: list, skill_type: str = "current"):
        """Update skills list (current, developing, or target)"""
        if skill_type in self.memory["skills"]:
            # Merge and deduplicate
            existing = set(self.memory["skills"][skill_type])
            existing.update(skills)
            self.memory["skills"][skill_type] = sorted(list(existing))
            self._save()
            logger.info(f"Updated {skill_type} skills: {len(skills)} added")

    def log_application(self, job_data: dict, match_score: int, status: str = "applied"):
        """Log a job application"""
        application = {
            "job_id": job_data.get("id", job_data.get("url", "unknown")),
            "job_title": job_data.get("title", "Unknown"),
            "company": job_data.get("company", "Unknown"),
            "url": job_data.get("url", ""),
            "platform": job_data.get("platform", "Unknown"),
            "match_score": match_score,
            "status": status,
            "applied_at": datetime.now().isoformat(),
            "outcome": None,
            "notes": ""
        }
        
        self.memory["applications"].append(application)
        self.memory["outcomes"]["total_applied"] += 1
        self._save()
        logger.info(f"Logged application to {job_data.get('company', 'Unknown')}")
        return application

    def update_outcome(self, job_id: str, outcome: str, notes: str = ""):
        """Update application outcome (interview, offer, rejection)"""
        for app in self.memory["applications"]:
            if app.get("job_id") == job_id or app.get("url") == job_id:
                app["outcome"] = outcome
                app["notes"] = notes
                app["outcome_at"] = datetime.now().isoformat()
                
                # Update aggregates
                if outcome == "interview":
                    self.memory["outcomes"]["interviews"] += 1
                elif outcome == "offer":
                    self.memory["outcomes"]["offers"] += 1
                elif outcome == "rejection":
                    self.memory["outcomes"]["rejections"] += 1
                
                self._save()
                logger.info(f"Updated outcome for {job_id}: {outcome}")
                return True
        return False

    def add_insight(self, insight: str, category: str = "general"):
        """Add a strategic insight from analysis"""
        self.memory["insights"].append({
            "text": insight,
            "category": category,
            "created_at": datetime.now().isoformat()
        })
        # Keep only last 50 insights
        self.memory["insights"] = self.memory["insights"][-50:]
        self._save()

    def set_career_goals(self, goals: list):
        """Set career goals"""
        self.memory["career_goals"] = goals
        self._save()

    def get_profile_summary(self) -> str:
        """Generate a human-readable profile summary"""
        profile = self.memory["profile"]
        skills = self.memory["skills"]
        outcomes = self.memory["outcomes"]
        
        name = profile.get("name", "User")
        current_role = profile.get("current_role", "Professional")
        skill_count = len(skills.get("current", []))
        target_roles = profile.get("target_roles", [])
        
        success_rate = 0
        if outcomes["total_applied"] > 0:
            success_rate = round((outcomes["interviews"] / outcomes["total_applied"]) * 100, 1)
        
        summary = f"{name} - {current_role}"
        summary += f"\n{skill_count} skills tracked"
        if target_roles:
            summary += f"\nTargeting: {', '.join(target_roles[:3])}"
        summary += f"\nApplications: {outcomes['total_applied']} applied, {outcomes['interviews']} interviews ({success_rate}% callback rate)"
        
        return summary

    def get_application_history(self, limit: int = 10) -> list:
        """Get recent application history"""
        return self.memory["applications"][-limit:]

    def get_success_metrics(self) -> dict:
        """Calculate success metrics from application history"""
        outcomes = self.memory["outcomes"]
        total = outcomes["total_applied"]
        
        if total == 0:
            return {
                "total_applied": 0,
                "interview_rate": 0,
                "offer_rate": 0,
                "pending": 0
            }
        
        return {
            "total_applied": total,
            "interviews": outcomes["interviews"],
            "offers": outcomes["offers"],
            "rejections": outcomes["rejections"],
            "interview_rate": round((outcomes["interviews"] / total) * 100, 1),
            "offer_rate": round((outcomes["offers"] / total) * 100, 1),
            "pending": total - outcomes["interviews"] - outcomes["rejections"]
        }

    def analyze_skill_gaps(self, job_skills_required: list) -> dict:
        """Analyze skill gaps based on job requirements"""
        current_skills = set(s.lower() for s in self.memory["skills"]["current"])
        required = set(s.lower() for s in job_skills_required)
        
        matched = current_skills.intersection(required)
        missing = required - current_skills
        extra = current_skills - required
        
        return {
            "matched": list(matched),
            "missing": list(missing),
            "extra_skills": list(extra)[:10],
            "match_percentage": round((len(matched) / len(required)) * 100, 1) if required else 0
        }

    def get_recommendations(self) -> list:
        """Generate personalized recommendations based on history"""
        recommendations = []
        metrics = self.get_success_metrics()
        
        if metrics["interview_rate"] < 10 and metrics["total_applied"] > 5:
            recommendations.append("📊 Low interview rate detected. Consider tailoring your resume more specifically to each job.")
        
        if metrics["total_applied"] == 0:
            recommendations.append("🚀 Start your job search! Upload your resume and discover matching opportunities.")
        
        developing_skills = self.memory["skills"]["developing"]
        if developing_skills:
            recommendations.append(f"📚 Keep developing: {', '.join(developing_skills[:3])}")
        
        target_roles = self.memory["profile"].get("target_roles", [])
        if not target_roles:
            recommendations.append("🎯 Set target roles to get better job recommendations.")
        
        # Check recent application patterns
        recent_apps = self.get_application_history(10)
        if recent_apps:
            avg_score = sum(a.get("match_score", 0) for a in recent_apps) / len(recent_apps)
            if avg_score < 50:
                recommendations.append("💡 Consider focusing on jobs with higher match scores (>60).")
        
        return recommendations if recommendations else ["✅ Your profile is well-optimized! Keep applying to good matches."]

    def to_dict(self) -> dict:
        """Export full memory as dictionary"""
        return self.memory.copy()

    def __repr__(self):
        return f"DigitalCareerTwin(user_id={self.user_id}, applications={self.memory['outcomes']['total_applied']})"
