from pathlib import Path
import pandas as pd
import re

from config.logging_config import get_logger
from config.constants import CAREER_INTEREST_PHRASES

logger = get_logger(__name__)


class ContextExtractor:
    """
    Extracts structured career information from
    natural-language user input.

    This is the initial extraction layer.
    """

    _PROFICIENCY_PATTERNS = {
        "Expert": ("expert", "expertise", "highly proficient", "advanced expert"),
        "Advanced": ("advanced", "strong in", "very good at", "very good in", "proficient in"),
        "Intermediate": ("intermediate", "comfortable with", "comfortable in", "good at", "good in"),
        "Beginner": ("beginner", "basic", "basics of", "beginning", "learning", "just started"),
    }
    _CAREER_INTEREST_ALIASES = {
        "ai": "Artificial Intelligence",
        "ml": "Machine Learning",
    }

    def _extract_skills(self, text, information):
        """
        Extracts skills and attempts to infer proficiency
        from natural-language context.
        """

        base_dir = Path(__file__).resolve().parent.parent.parent

        taxonomy_file = (
            base_dir
            / "data"
            / "seed"
            / "skill_taxonomy.csv"
        )

        if not taxonomy_file.exists():
            logger.warning(
                "Skill taxonomy file not found."
            )
            return

        taxonomy = pd.read_csv(taxonomy_file)

        for skill in taxonomy["skill_name"].dropna():

            skill_name = str(skill).strip()

            if not skill_name:
                continue

            pattern = (
                r"(?<!\w)"
                + re.escape(skill_name)
                + r"(?!\w)"
            )

            if not re.search(pattern, text, re.IGNORECASE):
                continue

            information["skills"][skill_name] = self._extract_skill_proficiency(text, skill_name)

    def _extract_skill_proficiency(self, text: str, skill_name: str) -> str:
        """Read proficiency only when it directly modifies the skill mention."""
        escaped_skill = re.escape(skill_name)
        for level, phrases in self._PROFICIENCY_PATTERNS.items():
            for phrase in phrases:
                prefix = re.escape(phrase).replace(r"\ ", r"\s+")
                pattern = rf"(?<!\w){prefix}(?:\s+in)?\s+{escaped_skill}(?!\w)"
                if re.search(pattern, text, re.IGNORECASE):
                    return level
        # An explicit first-person knowledge list is stronger evidence than an
        # isolated keyword, but remains below Advanced/Expert claims.  The
        # bounded list pattern avoids assigning a level to an unrelated skill
        # mentioned later in the paragraph.
        knowledge_list = (
            rf"(?<!\w)(?:i\s+)?(?:know|know\s+how\s+to\s+use|have\s+experience\s+with)\s+"
            rf"(?:[\w+#.]+\s*,\s*){{0,12}}(?:and\s+)?{escaped_skill}(?!\w)"
        )
        if re.search(knowledge_list, text, re.IGNORECASE):
            return "Intermediate"
        labelled_skill_list = (
            rf"(?<!\w)(?:technical\s+)?skills?\s*:\s*[^.;\n]*?"
            rf"(?<!\w){escaped_skill}(?!\w)"
        )
        if re.search(labelled_skill_list, text, re.IGNORECASE):
            return "Intermediate"
        return "Unknown"

    def _extract_situation_and_goal(self, text, information):
        lowered = text.lower()

        information["situation"] = text

        goal_patterns = [
            "want to work as",
            "want to work in",
            "want to be",
            "work as",
            "work in",
            "looking for",
            "want to become",
            "become",
            "want a career in",
            "want to switch",
            "want to change",
            "trying to move into",
            "interested in",
            "aiming for",
        ]

        for phrase in goal_patterns:
            if phrase in lowered:
                start = lowered.index(phrase)
                information["goal"] = text[start:].strip()
                break

    def extract(self, text: str) -> dict:
        if not text or not text.strip():
            return {}

        text = text.strip()

        information = {
            "name": None,
            "education": None,
            "branch": None,
            "current_year": None,
            "cgpa": None,
            "experience_years": None,
            "timeline_months": None,
            "timelines": [],
            "learning_hours_week": None,
            "skills": {},
            "positive_preferences": [],
            "negative_preferences": [],
            "career_interests": [],
            "existing_offer_lpa": None,
            "existing_offer_label": None,
            "user_type": None,
            "confidence": 0.0,
        }

        self._extract_education(text, information)
        self._extract_branch(text, information)
        self._extract_year(text, information)
        self._extract_cgpa(text, information)
        self._extract_experience(text, information)
        self._extract_timeline(text, information)
        self._extract_learning_hours(text, information)
        self._extract_existing_offer(text, information)
        self._extract_skills(text, information)
        self._extract_situation_and_goal(text, information)
        
        self._detect_user_type(text, information)
        self._extract_preferences(text, information)
        # A specialization mentioned in education is background, not a requested
        # career direction.  Limit role/domain detection to the extracted goal so
        # ``CSE (Data Science)`` does not fabricate an interest in Data Science.
        self._extract_career_interests(information.get("goal") or "", information)
        self._extract_behavioural_interests(text, information)

        if str(information["branch"]).lower() == "mechanical":
            information["career_interests"].append("Mechanical Engineering")

        information["confidence"] = self._calculate_confidence(
            information
        )

        logger.info(
            "Natural-language context extraction completed."
        )

        return information

    def _extract_education(self, text, information):
        patterns = [
            (r"\b(B\.?Tech|BTech)\b", re.IGNORECASE, 3),
            (r"(?<!\w)(B\.E\.|BE)(?!\w)", 0, 2),
            (r"\b(M\.?Tech|MTech)\b", re.IGNORECASE, 3),
            (r"(?<!\w)(M\.E\.|ME)(?!\w)", 0, 2),
            (r"\b(MBA)\b", re.IGNORECASE, 1),
            (r"\b(BCA)\b", re.IGNORECASE, 1),
            (r"\b(MCA)\b", re.IGNORECASE, 1),
            (r"\b(LLB|LLM)\b", re.IGNORECASE, 1),
            (r"\b(MBBS)\b", re.IGNORECASE, 1),
            (r"\b(BDS)\b", re.IGNORECASE, 1),
        ]
        matches = [
            (specificity, match.start(), match.group(1))
            for pattern, flags, specificity in patterns
            for match in re.finditer(pattern, text, flags)
        ]
        if matches:
            information["education"] = max(matches, key=lambda item: (item[0], -item[1]))[2]

    def _extract_branch(self, text, information):
        patterns = [
            (
                r"\b(?:CSE|Computer\s+Science(?:\s+and\s+Engineering)?)"
                r"\s*(?:[-/,()]|with\s+|and\s+)?\s*"
                r"(?:AI\s*/?\s*ML|AIML|Artificial\s+Intelligence(?:\s+and\s+"
                r"Machine\s+Learning)?)\b",
                "Computer Science and Engineering (AI/ML)",
            ),
            (
                r"\b(?:CSE|Computer\s+Science(?:\s+and\s+Engineering)?)"
                r"\s*(?:[-/,()]|with\s+|and\s+)?\s*Data\s+Science\b",
                "Computer Science and Engineering (Data Science)",
            ),
            (r"\bCSE\b", "Computer Science and Engineering"),
            r"(?:branch|speciali[sz]ation)\s*(?:is|:)?\s*(Mechanical(?: Engineering)?|Computer Science(?: and Engineering)?|Data Science|Civil(?: Engineering)?|Electrical(?: Engineering)?|Electronics(?: and Communication)?|Information Technology)\b",
            r"(?:B\.?Tech|B\.?E\.?|BE)\s+(?:in\s+)?(Mechanical(?: Engineering)?|Computer Science(?: and Engineering)?|Data Science|Civil(?: Engineering)?|Electrical(?: Engineering)?|Electronics(?: and Communication)?|Information Technology)\b",
        ]

        for pattern in patterns:
            if isinstance(pattern, tuple):
                expression, branch = pattern
                if re.search(expression, text, re.IGNORECASE):
                    information["branch"] = branch
                    return
                continue

            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                information["branch"] = match.group(1).strip(" .,")
                return

    def _extract_year(self, text, information):
        match = re.search(
            r"\b(1st|2nd|3rd|4th|first|second|third|fourth)\s*(?:year|yr)\b",
            text,
            re.IGNORECASE,
        )

        if match:
            year = {
                "first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th",
            }.get(match.group(1).lower(), match.group(1))
            information["current_year"] = year + " Year"
        elif re.search(r"\b(final\s*year|vii\s*(?:sem|semester)|viii\s*(?:sem|semester))\b", text, re.IGNORECASE):
            information["current_year"] = "Final Year"
        else:
            semester = re.search(r"\b([1-8])(?:st|nd|rd|th)?\s*(?:sem|semester)\b", text, re.IGNORECASE)
            if semester:
                information["current_year"] = f"{semester.group(1)}th Semester"

    def _extract_cgpa(self, text, information):
        match = re.search(
            r"(?:\b(\d+(?:\.\d+)?)\s*(?:cgpa|c\.g\.p\.a)\b|\b(?:cgpa|c\.g\.p\.a)\s*(?:is|:)?\s*(\d+(?:\.\d+)?)\b)",
            text,
            re.IGNORECASE,
        )

        if match:
            value = match.group(1) or match.group(2)
            information["cgpa"] = float(value)

    def _extract_experience(self, text, information):
        match = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\s*(?:of\s*)?(?:work\s*)?experience",
            text,
            re.IGNORECASE,
        )

        if match:
            information["experience_years"] = float(match.group(1))

    def _extract_timeline(self, text, information):
        pattern = re.compile(
            r"(?P<minimum>\d+)\s*(?:-|to)?\s*(?P<maximum>\d+)?\s*"
            r"(?P<unit>months?|mos?|years?|yrs?)",
            re.IGNORECASE,
        )
        timelines = []

        for match in pattern.finditer(text):
            multiplier = 12 if match.group("unit").lower().startswith(("year", "yr")) else 1
            minimum = int(match.group("minimum")) * multiplier
            maximum = int(match.group("maximum") or match.group("minimum")) * multiplier
            following = text[match.end():match.end() + 32].lower()

            if re.match(
                r"\s*(?:of\s+)?(?:work\s+|professional\s+)?(?:experience|exp\.?)\b",
                following,
            ):
                continue

            if re.match(r"\s*(?:for\s+)?(?:in[-\s]?|on[-\s]?)?campus\b", following):
                context = "campus"
            elif re.match(r"\s*(?:for\s+)?off[-\s]?campus\b", following):
                context = "off_campus"
            else:
                context = "general"

            timelines.append(
                {
                    "context": context,
                    "minimum_months": minimum,
                    "maximum_months": maximum,
                }
            )

        information["timelines"] = timelines
        if len(timelines) == 1 and timelines[0]["context"] == "general":
            information["timeline_months"] = timelines[0]["maximum_months"]

    def _extract_learning_hours(self, text, information):
        match = re.search(
            r"(\d+)\s*(?:hours?|hrs?)\s*(?:per|a|/)?\s*week",
            text,
            re.IGNORECASE,
        )

        if match:
            information["learning_hours_week"] = int(match.group(1))

    def _extract_existing_offer(self, text, information):
        match = re.search(
            r"(?:(TCS\s+Ninja)\s+)?offer\s+(?:of|at)\s*"
            r"(\d+(?:\.\d+)?)\s*(?:lpa|lakh(?:s)?\s+per\s+annum)",
            text,
            re.IGNORECASE,
        )
        if match:
            information["existing_offer_lpa"] = float(match.group(2))
            information["existing_offer_label"] = match.group(1) or "Current offer"

    def _detect_user_type(self, text, information):
        """
        Detects the user's primary type using multiple
        contextual signals rather than relying on one keyword.
        """

        lowered = text.lower()

        student_signals = [
            "student",
            "btech",
            "b.tech",
            "b.e",
            "college",
            "university",
            "semester",
            "year of study",
            "placements",
            "campus placement",
        ]

        fresher_signals = [
            "fresher",
            "fresh graduate",
            "just graduated",
            "recent graduate",
            "no experience",
            "0 years experience",
            "looking for my first job",
            "looking for first job",
            "first job",
            "first role",
        ]

        working_signals = [
            "working professional",
            "currently working",
            "my current job",
            "my job",
            "working as",
            "employed",
            "years of experience",
            "yrs of experience",
        ]

        switch_signals = [
            "career switch",
            "switch career",
            "switching career",
            "career change",
            "change my career",
            "change careers",
            "switch jobs",
            "job switch",
            "move into",
            "transition into",
            "transition to",
            "move from",
        ]

        if any(signal in lowered for signal in switch_signals):
            information["user_type"] = "career_switcher"
            return

        if any(signal in lowered for signal in fresher_signals):
            information["user_type"] = "fresher"
            return

        if (
            information.get("experience_years") is not None
            and information["experience_years"] > 0
        ):
            if any(
                signal in lowered
                for signal in switch_signals
            ):
                information["user_type"] = "career_switcher"
            else:
                information["user_type"] = "experienced_professional"

            return

        if any(
            signal in lowered
            for signal in working_signals
        ):
            information["user_type"] = "working_professional"
            return

        if any(
            signal in lowered
            for signal in student_signals
        ):
            information["user_type"] = "student"
            return

        information["user_type"] = "unknown"

    def _extract_preferences(self, text, information):
        lowered = text.lower()

        negative_patterns = {
            "no_networking": ["no networking", "avoid networking", "don't want networking", "do not want networking", "don't like networking", "do not like networking"],
            "no_client_facing": ["no client-facing", "no client facing", "avoid client-facing", "avoid client facing", "non-client-facing", "non client facing"],
            "no_travel": ["no travel", "avoid travel", "don't want to travel", "do not want to travel", "hate travel", "dislike travel"],
            "no_night_shifts": ["no night shift", "no night shifts", "no shift work", "avoid night shifts", "avoid shift work", "don't want night shifts", "don't want shift work", "do not want night shifts", "do not want shift work", "don't want to work nights", "do not want to work nights"],
            "no_heavy_coding": ["no heavy coding", "avoid heavy coding", "don't want coding", "do not want coding", "don't want to code", "don't want to code at all", "no coding", "avoid coding"],
        }

        if re.search(r"\b(?:no|avoid|don't want|do not want)\s+sales\b", lowered):
            information["negative_preferences"].append("no_sales")

        if re.search(
            r"\b(?:don't want|do not want|avoid)\s+(?:\w+\s+){0,4}"
            r"(?:or|and)\s+night\s+shifts?\b",
            lowered,
        ) and "no_night_shifts" not in information["negative_preferences"]:
            information["negative_preferences"].append("no_night_shifts")

        for preference, phrases in negative_patterns.items():
            if any(phrase in lowered for phrase in phrases):
                information["negative_preferences"].append(preference)

    def _calculate_confidence(self, information):
        fields = [
            "education",
            "current_year",
            "cgpa",
            "experience_years",
            "timeline_months",
            "learning_hours_week",
            "user_type",
        ]

        detected = sum(
            information[field] is not None
            for field in fields
        )

        return round(detected / len(fields), 2)

    def _extract_career_interests(self, text, information):
        """
        Extracts explicit career interests from role names and domains.
        """

        base_dir = Path(__file__).resolve().parent.parent.parent

        roles_file = (
            base_dir
            / "data"
            / "seed"
            / "seed_roles.csv"
        )

        if not roles_file.exists():
            logger.warning("Career roles dataset not found.")
            return

        roles = pd.read_csv(roles_file)
        lowered_text = text.lower()

        candidates = set()

        # Domains
        for value in roles["domain"].dropna():
            candidates.add(str(value).strip())

        # Specific career roles
        for value in roles["role_name"].dropna():
            candidates.add(str(value).strip())

        # Longest matches first prevents shorter terms
        # from interfering with more specific ones.
        candidates = sorted(
            candidates,
            key=len,
            reverse=True
        )

        for item in candidates:

            if not item:
                continue

            pattern = (
                r"(?<!\w)"
                + re.escape(item)
                + r"(?!\w)"
            )

            if re.search(pattern, text, re.IGNORECASE):
                if item not in information["career_interests"]:
                    information["career_interests"].append(item)

        for alias, canonical_interest in self._CAREER_INTEREST_ALIASES.items():
            if re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text, re.IGNORECASE):
                if canonical_interest not in information["career_interests"]:
                    information["career_interests"].append(canonical_interest)

    @staticmethod
    def _extract_behavioural_interests(text, information):
        """Recognize reviewed work-preference phrases without treating education as intent."""
        lowered = text.casefold()
        for canonical_interest, phrases in CAREER_INTEREST_PHRASES.items():
            if any(re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", lowered) for phrase in phrases):
                if canonical_interest not in information["career_interests"]:
                    information["career_interests"].append(canonical_interest)
