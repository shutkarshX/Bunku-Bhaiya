import json
from pathlib import Path

"""Curated NIET club directory for TEIN.

The initial directory is sourced from NIET's public student-club and
department club pages. Events and recruitment remain separate fields so they
can later be managed as first-class records.
"""

CLUB_SOURCE_URL = "https://www.niet.co.in/students-life/student-clubs-societies"
CLUB_DATA_DIR = Path(__file__).resolve().parent / "data" / "clubs"

CLUBS = (
    {
        "slug": "basketball",
        "name": "Basketball Club",
        "category": "Sports",
        "mark": "B",
        "description": "A campus sports club for students interested in basketball and team play.",
    },
    {
        "slug": "cricket",
        "name": "Cricket Club",
        "category": "Sports",
        "mark": "C",
        "description": "A campus sports club centered around cricket, practice, and competitive play.",
    },
    {
        "slug": "volleyball",
        "name": "Volleyball Club",
        "category": "Sports",
        "mark": "V",
        "description": "A student sports club for volleyball training, matches, and team activities.",
    },
    {
        "slug": "football",
        "name": "Football Club",
        "category": "Sports",
        "mark": "F",
        "description": "A campus football community for students who want to train, play, and compete.",
    },
    {
        "slug": "table-tennis",
        "name": "Table Tennis Club",
        "category": "Indoor Sports",
        "mark": "T",
        "description": "A welcoming space for table-tennis players, friendly matches, tournaments, and skill development.",
        "image_url": "https://www.niet.co.in/assets/frontend/images/table-tanis.webp",
    },
    {
        "slug": "chess",
        "name": "Chess Club",
        "category": "Indoor Sports",
        "mark": "♟",
        "description": "A strategy-focused club for casual games, tournaments, and improving chess skills.",
    },
    {
        "slug": "dodge-gaming",
        "name": "Dodge Gaming Club",
        "category": "Gaming",
        "mark": "D",
        "description": "A gaming community for competitive and recreational gaming, skill development, and student collaboration.",
        "image_url": "https://www.niet.co.in/assets/frontend/images/gaming-club.webp",
    },
    {
        "slug": "yoga",
        "name": "Yoga Club",
        "category": "Wellness",
        "mark": "Y",
        "description": "A student community promoting physical and mental well-being through yoga practice.",
    },
    {
        "slug": "editorial",
        "name": "Editorial Club",
        "category": "Cultural & Hobby",
        "mark": "E",
        "description": "A platform for writing, journalism, creative expression, critical thinking, and sharing ideas.",
    },
    {
        "slug": "harmonics",
        "name": "Harmonics",
        "category": "Music",
        "mark": "H",
        "description": "NIET's music club, encouraging musical development and giving students opportunities to perform and collaborate.",
    },
    {
        "slug": "juventas",
        "name": "Juventas",
        "category": "Dance",
        "mark": "J",
        "description": "NIET's dance club, welcoming different dance forms and providing opportunities for practice, performances, and competitions.",
    },
    {
        "slug": "green-gold-society",
        "name": "Green Gold Society",
        "category": "Environment & Welfare",
        "mark": "G",
        "description": "A society focused on environmental awareness, conservation, and animal welfare.",
    },
    {
        "slug": "kalakriti",
        "name": "Kalakriti",
        "category": "Fine Arts",
        "mark": "K",
        "description": "The fine-arts and paint club, offering students a platform for artistic exploration, exhibitions, workshops, and competitions.",
    },
    {
        "slug": "megapixels",
        "name": "Megapixels",
        "category": "Photography & Videography",
        "mark": "M",
        "description": "A photography and videography community focused on visual storytelling, learning, collaboration, and creative expression.",
    },
    {
        "slug": "khushiyan-baaton",
        "name": "Khushiyan Baaton",
        "category": "Social Service",
        "mark": "K",
        "description": "A community-driven club focused on spreading happiness through social initiatives, support for underprivileged communities, and creative activities.",
    },
    {
        "slug": "nritya-bhakti",
        "name": "Nrityabhakti",
        "category": "Traditional Dance",
        "mark": "N",
        "description": "A traditional dance club celebrating cultural diversity through classical, folk, and other dance forms.",
    },
    {
        "slug": "kathputliyan",
        "name": "Kathputliyan",
        "category": "Theatre",
        "mark": "K",
        "description": "The theatre club provides a stage for storytelling, performance, creativity, and collaborative productions.",
    },
    {
        "slug": "hope-in-darkness",
        "name": "Hope in Darkness",
        "category": "Well-being",
        "mark": "H",
        "description": "A club focused on conversations around mental well-being, personal development, workshops, and supportive community.",
    },
    {
        "slug": "spectrum",
        "name": "Spectrum",
        "category": "Cinematography",
        "mark": "S",
        "description": "A cinematography club for filmmakers and creators exploring visual storytelling, workshops, and practical filmmaking.",
    },
    {
        "slug": "conventus",
        "name": "Conventus",
        "category": "Cultural & Hobby",
        "mark": "C",
        "description": "NIET's Model United Nations society, focused on discussion, diplomacy, public speaking, research, and conference-style simulations.",
        "image_url": "https://www.niet.co.in/assets/frontend/images/conventus-club.webp",
    },
    {
        "slug": "reboot",
        "name": "Reboot",
        "category": "Technical",
        "mark": "R",
        "description": "A technical club combining coding, quizzes, competitions, and hands-on technology exploration.",
    },
    {
        "slug": "gdsc",
        "name": "GDSC",
        "category": "Technical",
        "mark": "G",
        "description": "A technology-focused student community covering coding, development, workshops, seminars, and practical learning.",
    },
    {
        "slug": "geeksforgeeks",
        "name": "GeeksforGeeks Student Chapter",
        "category": "Technical",
        "mark": "G",
        "description": "A technical student chapter focused on coding, development, workshops, and practical IT skills.",
    },
    {
        "slug": "csi",
        "name": "CSI Student Chapter",
        "category": "Technical",
        "mark": "C",
        "description": "The Computer Society of India student chapter at NIET, with students participating in and organizing technical activities.",
    },
    {
        "slug": "cyber-invaders",
        "name": "Cyber Invaders",
        "category": "Cybersecurity",
        "mark": "C",
        "description": "A cybersecurity club focused on hands-on learning, security workshops, and Capture The Flag activities.",
    },
    {
        "slug": "ekume",
        "name": "Ekume",
        "category": "Technical & Social",
        "mark": "E",
        "description": "A techno-social student club focused on confidence, communication, skills development, and engaging activities.",
    },
    {
        "slug": "pronetix",
        "name": "ProNetiX",
        "category": "Technical",
        "mark": "P",
        "description": "A technical community for B.Tech and M.Tech Integrated students, offering workshops, projects, seminars, and industry-oriented learning.",
    },
    {
        "slug": "athletics",
        "name": "Athletics Club",
        "category": "Sports",
        "mark": "A",
        "description": "Sports Club discipline covering running, jumping, shotput, and javelin throw.",
    },
    {
        "slug": "kabaddi",
        "name": "Kabaddi Club",
        "category": "Sports",
        "mark": "K",
        "description": "A Sports Club discipline for kabaddi and team competition.",
    },
    {
        "slug": "carrom",
        "name": "Carrom",
        "category": "Indoor Sports",
        "mark": "C",
        "description": "An indoor sports club activity listed under NIET's Sports Club.",
    },
    {
        "slug": "badminton",
        "name": "Badminton Club",
        "category": "Sports",
        "mark": "B",
        "description": "A Sports Club discipline for badminton practice and competition.",
    },
    {
        "slug": "kho-kho",
        "name": "Kho-Kho",
        "category": "Sports",
        "mark": "K",
        "description": "A Sports Club discipline listed among NIET's sports activities.",
    },
    {
        "slug": "cypher",
        "name": "Cypher",
        "category": "Cultural",
        "mark": "C",
        "description": "A rap-singing club exploring dance, rap, beatboxing, and hip-hop culture.",
    },
    {
        "slug": "jetsetters",
        "name": "Jetsetters",
        "category": "Social",
        "mark": "J",
        "description": "A youth tourism club focused on heritage, landscapes, exploration, and heritage walks.",
    },
    {
        "slug": "alma-mater",
        "name": "Alma Maters",
        "category": "Social",
        "mark": "A",
        "description": "NIET's alumni interaction club for graduate engagement, experience sharing, and collaboration.",
    },
    {
        "slug": "emergex",
        "name": "EmergeX",
        "category": "Technical",
        "mark": "E",
        "description": "An emerging-technologies club covering AI, Machine Learning, IoT, Data Science, and Biotechnology.",
    },
    {
        "slug": "codechef-niet",
        "name": "CodeChef NIET Chapter",
        "category": "Technical",
        "mark": "C",
        "description": "A coding community centred on problem-solving, creativity, and building solutions.",
    },
    {
        "slug": "signodes",
        "name": "Signodes",
        "category": "Technical",
        "mark": "S",
        "description": "An IoT club encouraging skills, knowledge, related-domain exploration, and peer learning.",
    },
    {
        "slug": "aerobots",
        "name": "Aerobots Club",
        "category": "Technical",
        "mark": "A",
        "description": "A robotics club focused on designing, constructing, and operating robots and drones.",
    },
    {
        "slug": "iste",
        "name": "ISTE Club",
        "category": "Technical",
        "mark": "I",
        "description": "The NIET Student Chapter of the Indian Society of Technical Education.",
    },
    {
        "slug": "technocrafts",
        "name": "Technocrafts Club",
        "category": "Technical",
        "mark": "T",
        "description": "An IT Department student club for technical events.",
    },
    {
        "slug": "codetronics",
        "name": "CodeTronics",
        "category": "Technical",
        "mark": "C",
        "description": "An Electronics and Communication Engineering club for departmental technical events.",
    },
    {
        "slug": "iete",
        "name": "IETE Students' Forum",
        "category": "Technical",
        "mark": "I",
        "description": "The NIET Student Chapter of IETE, focused on electronics, telecommunications, workshops, seminars, and hands-on projects.",
    },
    {
        "slug": "cloudshastra",
        "name": "CloudShastra",
        "category": "Technical",
        "mark": "C",
        "description": "A CS departmental club focused on cloud computing, technical challenges, competitions, and industry tech talks.",
    },
    {
        "slug": "metaverse",
        "name": "The Metaverse Club",
        "category": "Technical",
        "mark": "M",
        "description": "A club exploring AR, VR, MR, immersive technologies, hands-on projects, and collaborative learning.",
    },
    {
        "slug": "design-thinkers",
        "name": "Design Thinkers Club",
        "category": "Technical",
        "mark": "D",
        "description": "A design-thinking community for creative problem-solving and real-world challenges.",
    },
    {
        "slug": "innominds",
        "name": "InnoMinds Club",
        "category": "Technical",
        "mark": "I",
        "description": "A CS department tech club focused on innovation, emerging technology, talk shows, designing, and collaboration.",
    },
    {
        "slug": "pratibimba",
        "name": "PratibiMBA",
        "category": "Technical",
        "mark": "P",
        "description": "NIET's core business club covering HR, Finance, Marketing, Economics, case studies, simulations, and expert sessions.",
    },
    {
        "slug": "nexus",
        "name": "NEXUS Club",
        "category": "Technical",
        "mark": "N",
        "description": "An AI-focused community exploring artificial intelligence, machine learning, applications, algorithms, and innovation.",
    },
    {
        "slug": "tech-entrepreneurship-collaboration",
        "name": "Tech Entrepreneurship and Collaboration Club",
        "category": "Technical",
        "mark": "T",
        "description": "A technology entrepreneurship hub for mentorship, networking, collaborative projects, and startup culture.",
    },
    {
        "slug": "the-stage",
        "name": "The Stage",
        "category": "Technical",
        "mark": "T",
        "description": "A personality-development club focused on interpersonal skills, confidence, impromptu speaking, and creative expression.",
    },

)


def _load_club_overrides(slug):
    """Load optional human-editable curation data for one club."""
    legacy_path = CLUB_DATA_DIR / f"{slug}.json"
    profile_path = CLUB_DATA_DIR / slug / "profile.json"

    data = {}

    # New folder-based model. Keep the old flat JSON as a compatibility
    # fallback while clubs are migrated incrementally.
    for path in (legacy_path, profile_path):
        if not path.exists():
            continue
        try:
            with path.open("r", encoding="utf-8") as handle:
                loaded = json.load(handle)
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(loaded, dict):
            data.update(loaded)

    return data


def _with_source(club):
    """Return a stable public club record with optional enrichment slots.

    The NIET directory is the baseline, not a permanent source of truth.
    Later curation can add current names, aliases, links, activities,
    recruitment details, events, and additional sources without changing the
    templates or route layer.
    """
    overrides = _load_club_overrides(club.get("slug", ""))
    club = {**club, **overrides}

    sources = list(club.get("sources", [])) or [
        {
            "type": "official",
            "label": "NIET student-club information",
            "url": CLUB_SOURCE_URL,
            "supports": ["identity", "category", "description"],
        }
    ]

    return {
        **club,
        # These are curated current values. Historical/alternate names stay
        # here instead of silently replacing the stable slug.
        "aliases": list(club.get("aliases", [])),
        "links": dict(club.get("links", {})),
        "activities": list(club.get("activities", [])),
        "events": list(club.get("events", [])),
        "recruitment": club.get("recruitment"),
        # Sources describe where information came from; they do not
        # automatically become the current truth. Curation decides that.
        "sources": sources,
        "curation": {
            "status": club.get("curation_status", "baseline"),
            "last_reviewed": club.get("last_reviewed"),
        },
        # Keep this field for existing templates/consumers while sources grow.
        "source_url": club.get("source_url", CLUB_SOURCE_URL),
    }


def get_clubs():
    """Return the currently published club directory."""
    return [_with_source(club) for club in CLUBS]


def get_club(slug):
    """Return a published club by slug, or None when it does not exist."""
    normalized = str(slug or "").strip().lower()
    club = next(
        (club for club in CLUBS if club.get("slug") == normalized),
        None,
    )
    return _with_source(club) if club else None
