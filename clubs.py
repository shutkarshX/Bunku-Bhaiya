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


# Complete club-section enrichment extracted from NIET Student's Handbook (Section 18, pp. 38–47).
# This is deliberately kept as a data-layer fallback so every published club can expose
# the handbook material even when its individual profile file has not been fully curated.
HANDBOOK_CLUB_CONTEXT = {
    "all": [
        {
            "label": "Club system",
            "text": "NIET's Student Welfare Committee (SWC), headed by the Dean Students Welfare, provides a platform for student opinions, suggestions, complaints and demands. The handbook states that various clubs are formed under the SWC to organize co-curricular and extra-curricular activities."
        },
        {
            "label": "Student-led activities",
            "text": "The handbook describes club and team activities as student-driven and says new initiatives are welcomed."
        }
    ],
    "Sports Club": [
        {
            "label": "Sports context",
            "text": "Sports activities are described as being supported by qualified coaches and regular practice, with emphasis on wellness, team cohesion, sportsmanship, leadership and team skills."
        },
        {
            "label": "Sports events",
            "text": "The handbook says a mega annual sports fest is organized on campus and that students participate in sports activities throughout the academic session."
        },
        {
            "label": "Sports facilities",
            "text": "Indoor and outdoor sports facilities are available at both campuses, with a full-time Sports Officer responsible for sports and gymnasium facilities. The handbook also mentions affiliated Football Club and 22 Yards Cricket Club."
        }
    ],
}

HANDBOOK_CLUB_DETAILS = {
    "basketball": {
        "department": "Sports Club",
        "handbook_summary": "Basketball Club is one of the Sports Club disciplines listed by NIET.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Basketball Club is one of the Sports Club disciplines listed by NIET."
            },
            {
                "label": "Activities / focus",
                "text": "Team sport; basketball practice and competition."
            },
            {
                "label": "Facilities / context",
                "text": "Sports facilities are available at both campuses under qualified coaching and Sports Officer supervision."
            }
        ],
        "activities": [
            "Team sport",
            "basketball practice and competition."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "cricket": {
        "department": "Sports Club",
        "handbook_summary": "Cricket Club is one of the Sports Club disciplines listed by NIET.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Cricket Club is one of the Sports Club disciplines listed by NIET."
            },
            {
                "label": "Activities / focus",
                "text": "Cricket practice; team sport; annual sports activity."
            },
            {
                "label": "Facilities / context",
                "text": "NIET lists a Cricket/Football playground at Plot 19, 9,153 sqm, and also mentions the affiliated 22 Yards Cricket Club."
            }
        ],
        "activities": [
            "Cricket practice",
            "team sport",
            "annual sports activity."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "volleyball": {
        "department": "Sports Club",
        "handbook_summary": "Volleyball Club is one of the Sports Club disciplines listed by NIET.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Volleyball Club is one of the Sports Club disciplines listed by NIET."
            },
            {
                "label": "Activities / focus",
                "text": "Volleyball practice; team sport; annual sports activity."
            },
            {
                "label": "Facilities / context",
                "text": "Two volleyball courts are listed: Plot 19 and Plot 14 campus grounds."
            }
        ],
        "activities": [
            "Volleyball practice",
            "team sport",
            "annual sports activity."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "football": {
        "department": "Sports Club",
        "handbook_summary": "Football Club is one of the Sports Club disciplines listed by NIET.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Football Club is one of the Sports Club disciplines listed by NIET."
            },
            {
                "label": "Activities / focus",
                "text": "Football practice; team sport; annual sports activity."
            },
            {
                "label": "Facilities / context",
                "text": "NIET lists one Cricket/Football playground at Plot 19, 9,153 sqm, and mentions an affiliated Football Club."
            }
        ],
        "activities": [
            "Football practice",
            "team sport",
            "annual sports activity."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "table-tennis": {
        "department": "Sports Club",
        "handbook_summary": "Table Tennis is listed among NIET's Sports Club activities.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Table Tennis is listed among NIET's Sports Club activities."
            },
            {
                "label": "Activities / focus",
                "text": "Indoor sport; practice; matches."
            },
            {
                "label": "Facilities / context",
                "text": "Indoor Games facilities covering Chess, Table Tennis and Carrom are listed at three locations: Plot 19 C Block Boys Hostel, Sarojini Girls Hostel and Plot 14 OM Boys Hostel."
            }
        ],
        "activities": [
            "Indoor sport",
            "practice",
            "matches."
        ],
        "handbook_pages": [
            39,
            47
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    47
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "chess": {
        "department": "Sports Club",
        "handbook_summary": "Chess is listed among NIET's Sports Club activities.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Chess is listed among NIET's Sports Club activities."
            },
            {
                "label": "Activities / focus",
                "text": "Indoor sport; strategy games; practice."
            },
            {
                "label": "Facilities / context",
                "text": "Chess is included in the three Indoor Games facilities listed at Plot 19 C Block Boys Hostel, Sarojini Girls Hostel and Plot 14 OM Boys Hostel."
            }
        ],
        "activities": [
            "Indoor sport",
            "strategy games",
            "practice."
        ],
        "handbook_pages": [
            39,
            47
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    47
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "dodge-gaming": {
        "department": "Sports Club",
        "handbook_summary": "Dodge Gaming is identified by NIET as its eSports Club.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Dodge Gaming is identified by NIET as its eSports Club."
            },
            {
                "label": "Activities / focus",
                "text": "eSports; competitive gaming; gaming activities."
            },
            {
                "label": "Facilities / context",
                "text": "NIET explicitly lists Dodge Gaming as the eSports Club."
            }
        ],
        "activities": [
            "eSports",
            "competitive gaming",
            "gaming activities."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "yoga": {
        "department": "Sports Club",
        "handbook_summary": "Yoga Club is one of NIET's Sports Club disciplines.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Yoga Club is one of NIET's Sports Club disciplines."
            },
            {
                "label": "Activities / focus",
                "text": "Yoga; fitness; wellness; regular practice."
            },
            {
                "label": "Facilities / context",
                "text": "NIET describes sports and fitness as integral, with qualified coaches, regular practice and facilities at both campuses."
            }
        ],
        "activities": [
            "Yoga",
            "fitness",
            "wellness",
            "regular practice."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "athletics": {
        "department": "Sports Club",
        "handbook_summary": "Athletics Club is listed as a Sports Club discipline covering running, jumping, shotput and javelin throw.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Athletics Club is listed as a Sports Club discipline covering running, jumping, shotput and javelin throw."
            },
            {
                "label": "Activities / focus",
                "text": "Running; jumping; shotput; javelin throw."
            },
            {
                "label": "Facilities / context",
                "text": "NIET lists Athletics with four disciplines: running, jumping, shotput and javelin throw."
            }
        ],
        "activities": [
            "Running",
            "jumping",
            "shotput",
            "javelin throw."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "kabaddi": {
        "department": "Sports Club",
        "handbook_summary": "Kabaddi Club is one of the Sports Club disciplines listed by NIET.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Kabaddi Club is one of the Sports Club disciplines listed by NIET."
            },
            {
                "label": "Activities / focus",
                "text": "Kabaddi; team sport; competition."
            },
            {
                "label": "Facilities / context",
                "text": "Listed under the Sports Club; NIET describes sports activities as developing leadership and team skills."
            }
        ],
        "activities": [
            "Kabaddi",
            "team sport",
            "competition."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "carrom": {
        "department": "Sports Club",
        "handbook_summary": "Carrom is listed among NIET's Sports Club activities.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Carrom is listed among NIET's Sports Club activities."
            },
            {
                "label": "Activities / focus",
                "text": "Indoor sport; board game; practice."
            },
            {
                "label": "Facilities / context",
                "text": "Carrom is included in the Indoor Games facilities listed at three locations."
            }
        ],
        "activities": [
            "Indoor sport",
            "board game",
            "practice."
        ],
        "handbook_pages": [
            39,
            47
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    47
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "badminton": {
        "department": "Sports Club",
        "handbook_summary": "Badminton Club is one of the Sports Club disciplines listed by NIET.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Badminton Club is one of the Sports Club disciplines listed by NIET."
            },
            {
                "label": "Activities / focus",
                "text": "Badminton; practice; competition."
            },
            {
                "label": "Facilities / context",
                "text": "Four badminton courts are listed: Plot 19 C Block Boys Hostel, Sarojini Girls Hostel, and two at Plot 14 campus ground."
            }
        ],
        "activities": [
            "Badminton",
            "practice",
            "competition."
        ],
        "handbook_pages": [
            39,
            47
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    47
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "kho-kho": {
        "department": "Sports Club",
        "handbook_summary": "Kho-Kho is listed among NIET's Sports Club activities.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Kho-Kho is listed among NIET's Sports Club activities."
            },
            {
                "label": "Activities / focus",
                "text": "Kho-Kho; team sport; competition."
            },
            {
                "label": "Facilities / context",
                "text": "Listed under the Sports Club."
            }
        ],
        "activities": [
            "Kho-Kho",
            "team sport",
            "competition."
        ],
        "handbook_pages": [
            39
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39
                ]
            }
        ],
        "department_note": "Sports Club"
    },
    "juventas": {
        "department": "Cultural Club",
        "handbook_summary": "Juventas is NIET's Contemporary Dance Club, providing a platform to express creativity, enhance dance skills and embrace diverse dance styles.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Juventas is NIET's Contemporary Dance Club, providing a platform to express creativity, enhance dance skills and embrace diverse dance styles."
            },
            {
                "label": "Activities / focus",
                "text": "Dance; contemporary dance; creative expression; performances; theme-based events."
            },
            {
                "label": "Facilities / context",
                "text": "The dance club brings together students who love dancing, helps members enhance skills and overcome fears, and organises theme-based events around social causes."
            }
        ],
        "activities": [
            "Dance",
            "contemporary dance",
            "creative expression",
            "performances",
            "theme-based events."
        ],
        "handbook_pages": [
            39,
            45
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    45
                ]
            }
        ],
        "department_note": "Cultural Club"
    },
    "harmonics": {
        "department": "Cultural Club",
        "handbook_summary": "Harmonics is NIET's official Music Club/Society, created to bring talented musicians to the stage and engage audiences through musical experiences.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Harmonics is NIET's official Music Club/Society, created to bring talented musicians to the stage and engage audiences through musical experiences."
            },
            {
                "label": "Activities / focus",
                "text": "Music; musical development; performances; musical events; cultural festivals; local competitions."
            },
            {
                "label": "Facilities / context",
                "text": "Music Room 306 is listed as an infrastructural facility. The club also represents NIET at cultural festivals and local competitions outside the institute."
            }
        ],
        "activities": [
            "Music",
            "musical development",
            "performances",
            "musical events",
            "cultural festivals",
            "local competitions."
        ],
        "handbook_pages": [
            39,
            45
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    45
                ]
            }
        ],
        "department_note": "Cultural Club"
    },
    "kathputliyan": {
        "department": "Cultural Club",
        "handbook_summary": "Kathputliyan is NIET's Theater Club, built around storytelling, performing arts and stage expression.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Kathputliyan is NIET's Theater Club, built around storytelling, performing arts and stage expression."
            },
            {
                "label": "Activities / focus",
                "text": "Theatre; storytelling; stage performance; street theatre; stage theatre."
            },
            {
                "label": "Facilities / context",
                "text": "The Theatre Club has street and stage sections named Kathputliyaan and The Jokers respectively. NIET also says independent theatre groups are regularly mentored by the clubs and founding groups."
            }
        ],
        "activities": [
            "Theatre",
            "storytelling",
            "stage performance",
            "street theatre",
            "stage theatre."
        ],
        "handbook_pages": [
            39,
            45,
            46
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    39,
                    45,
                    46
                ]
            }
        ],
        "department_note": "Cultural Club"
    },
    "nritya-bhakti": {
        "department": "Cultural Club",
        "handbook_summary": "Nritya Bhakti is NIET's Traditional Dance Club, celebrating diversity and cultural appreciation through classical, folk and other dance forms.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Nritya Bhakti is NIET's Traditional Dance Club, celebrating diversity and cultural appreciation through classical, folk and other dance forms."
            },
            {
                "label": "Activities / focus",
                "text": "Classical dance; folk dance; cultural performance; heritage."
            },
            {
                "label": "Facilities / context",
                "text": "The Cultural Clubs section lists Nritya Bhakti as the Traditional Dance Club."
            }
        ],
        "activities": [
            "Classical dance",
            "folk dance",
            "cultural performance",
            "heritage."
        ],
        "handbook_pages": [
            40,
            45
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40,
                    45
                ]
            }
        ],
        "department_note": "Cultural Club"
    },
    "cypher": {
        "department": "Cultural Club",
        "handbook_summary": "Cypher is NIET's rap-singing club and a space for students to explore dance, rap and beatboxing while celebrating hip-hop culture.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Cypher is NIET's rap-singing club and a space for students to explore dance, rap and beatboxing while celebrating hip-hop culture."
            },
            {
                "label": "Activities / focus",
                "text": "Rap; dance; beatboxing; hip-hop culture; performance."
            },
            {
                "label": "Facilities / context",
                "text": "The club is described as a hub for emerging artists."
            }
        ],
        "activities": [
            "Rap",
            "dance",
            "beatboxing",
            "hip-hop culture",
            "performance."
        ],
        "handbook_pages": [
            40
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40
                ]
            }
        ],
        "department_note": "Cultural Club"
    },
    "editorial": {
        "department": "Hobby Club",
        "handbook_summary": "Sang Rachna, identified in the handbook as the Editorial Club, supports expression and communication through poetry, scripting, stand-up comedy, anchoring and technical writing.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Sang Rachna, identified in the handbook as the Editorial Club, supports expression and communication through poetry, scripting, stand-up comedy, anchoring and technical writing."
            },
            {
                "label": "Activities / focus",
                "text": "Poetry; scripting; stand-up comedy; anchoring; technical writing; debates; symposia; public speaking."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says the Editorial Club organises debates and symposia to help students speak before audiences and overcome stage fear."
            }
        ],
        "activities": [
            "Poetry",
            "scripting",
            "stand-up comedy",
            "anchoring",
            "technical writing",
            "debates",
            "symposia",
            "public speaking."
        ],
        "handbook_pages": [
            40,
            46
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40,
                    46
                ]
            }
        ],
        "department_note": "Hobby Club"
    },
    "kalakriti": {
        "department": "Hobby Club",
        "handbook_summary": "Kalakriti is NIET's Fine Arts and Paint Club, a community for art, craft and decor.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Kalakriti is NIET's Fine Arts and Paint Club, a community for art, craft and decor."
            },
            {
                "label": "Activities / focus",
                "text": "Art; craft; decor; workshops; exhibitions; collaborative projects; posters; banners; artwork; poster-making."
            },
            {
                "label": "Facilities / context",
                "text": "Kalakriti contributes posters, banners and artwork to campus events and organises poster-making and similar art events."
            }
        ],
        "activities": [
            "Art",
            "craft",
            "decor",
            "workshops",
            "exhibitions",
            "collaborative projects",
            "posters",
            "banners",
            "artwork",
            "poster-making."
        ],
        "handbook_pages": [
            40,
            46
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40,
                    46
                ]
            }
        ],
        "department_note": "Hobby Club"
    },
    "conventus": {
        "department": "Hobby Club",
        "handbook_summary": "Conventus is NIET's Model United Nations club and a platform for aspiring leaders and communicators.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Conventus is NIET's Model United Nations club and a platform for aspiring leaders and communicators."
            },
            {
                "label": "Activities / focus",
                "text": "Model United Nations; debates; anchoring; guest speakers; author meet-ups; creative writing; technical writing."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says Conventus organises MUN conferences and debate competitions, plus anchoring, guest-speaker sessions and author meet-ups."
            }
        ],
        "activities": [
            "Model United Nations",
            "debates",
            "anchoring",
            "guest speakers",
            "author meet-ups",
            "creative writing",
            "technical writing."
        ],
        "handbook_pages": [
            40
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40
                ]
            }
        ],
        "department_note": "Hobby Club"
    },
    "spectrum": {
        "department": "Hobby Club",
        "handbook_summary": "Spectrum is NIET's Videography Club and a creative hub for cinematic shooting, editing, graphic designing and photoshoots.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Spectrum is NIET's Videography Club and a creative hub for cinematic shooting, editing, graphic designing and photoshoots."
            },
            {
                "label": "Activities / focus",
                "text": "Cinematic shooting; editing; graphic design; photoshoots; visual storytelling."
            },
            {
                "label": "Facilities / context",
                "text": "The club brings together students interested in visual storytelling and combines shooting, graphics and editing."
            }
        ],
        "activities": [
            "Cinematic shooting",
            "editing",
            "graphic design",
            "photoshoots",
            "visual storytelling."
        ],
        "handbook_pages": [
            40
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40
                ]
            }
        ],
        "department_note": "Hobby Club"
    },
    "megapixels": {
        "department": "Hobby Club",
        "handbook_summary": "Megapixels is NIET's Photography Club, open to beginners and experienced photographers and focused on visual storytelling.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Megapixels is NIET's Photography Club, open to beginners and experienced photographers and focused on visual storytelling."
            },
            {
                "label": "Activities / focus",
                "text": "Photography; workshops; outings; exhibitions; photo walks; editing challenges; contests; critique sessions; collaborative projects."
            },
            {
                "label": "Facilities / context",
                "text": "NIET says Megapixel covers extracurricular and academic activities, was established in 2015, and has a student team interested in capturing campus moments."
            }
        ],
        "activities": [
            "Photography",
            "workshops",
            "outings",
            "exhibitions",
            "photo walks",
            "editing challenges",
            "contests",
            "critique sessions",
            "collaborative projects."
        ],
        "handbook_pages": [
            40,
            46
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    40,
                    46
                ]
            }
        ],
        "department_note": "Hobby Club"
    },
    "khushiyan-baaton": {
        "department": "Social Club",
        "handbook_summary": "Khushiyan Baaton is NIET's socio-welfare club, using social activities and welfare programmes to contribute within and beyond campus.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Khushiyan Baaton is NIET's socio-welfare club, using social activities and welfare programmes to contribute within and beyond campus."
            },
            {
                "label": "Activities / focus",
                "text": "Social welfare; cultural festivals; community activities; orphanage visits; old-age home visits; donation camps."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes visits to orphanages and old-age homes and camps for cloth donation, stationery distribution and sweet distribution."
            }
        ],
        "activities": [
            "Social welfare",
            "cultural festivals",
            "community activities",
            "orphanage visits",
            "old-age home visits",
            "donation camps."
        ],
        "handbook_pages": [
            41,
            46
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    41,
                    46
                ]
            }
        ],
        "department_note": "Social Club"
    },
    "green-gold-society": {
        "department": "Social Club",
        "handbook_summary": "Green Gold Society is NIET's environmentalist club, promoting sustainable practices, eco-consciousness and environmental awareness.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Green Gold Society is NIET's environmentalist club, promoting sustainable practices, eco-consciousness and environmental awareness."
            },
            {
                "label": "Activities / focus",
                "text": "Environmental awareness; sustainable practices; nature walks; workshops; community projects; conservation; plantation programmes."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes plantation programmes in and around Greater Noida and awareness about greenery and healthy benefits from nature."
            }
        ],
        "activities": [
            "Environmental awareness",
            "sustainable practices",
            "nature walks",
            "workshops",
            "community projects",
            "conservation",
            "plantation programmes."
        ],
        "handbook_pages": [
            41,
            46
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    41,
                    46
                ]
            }
        ],
        "department_note": "Social Club"
    },
    "hope-in-darkness": {
        "department": "Social Club",
        "handbook_summary": "Hope In Darkness is NIET's mental wellness club, promoting mental health awareness, personal growth and open dialogue.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Hope In Darkness is NIET's mental wellness club, promoting mental health awareness, personal growth and open dialogue."
            },
            {
                "label": "Activities / focus",
                "text": "Mental health awareness; personal growth; open dialogue; creative awareness; communication; healthy relationships."
            },
            {
                "label": "Facilities / context",
                "text": "The club uses diverse art forms beyond conventional methods to spread awareness and support communication and healthy relationships."
            }
        ],
        "activities": [
            "Mental health awareness",
            "personal growth",
            "open dialogue",
            "creative awareness",
            "communication",
            "healthy relationships."
        ],
        "handbook_pages": [
            41
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    41
                ]
            }
        ],
        "department_note": "Social Club"
    },
    "jetsetters": {
        "department": "Social Club",
        "handbook_summary": "Jetsetters is NIET's Youth Tourism Club focused on India's heritage, landscapes, discovery, connection and adventure.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Jetsetters is NIET's Youth Tourism Club focused on India's heritage, landscapes, discovery, connection and adventure."
            },
            {
                "label": "Activities / focus",
                "text": "Tourism; heritage; exploration; heritage walks; cultural discovery."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes heritage walks and the club's focus on historical treasures and India's diverse landscapes."
            }
        ],
        "activities": [
            "Tourism",
            "heritage",
            "exploration",
            "heritage walks",
            "cultural discovery."
        ],
        "handbook_pages": [
            41
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    41
                ]
            }
        ],
        "department_note": "Social Club"
    },
    "alma-mater": {
        "department": "Social Club",
        "handbook_summary": "Alma Maters is NIET's official alumni interaction club, created to keep graduates engaged and connected.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Alma Maters is NIET's official alumni interaction club, created to keep graduates engaged and connected."
            },
            {
                "label": "Activities / focus",
                "text": "Alumni interaction; experience sharing; engagement; collaboration; networking."
            },
            {
                "label": "Facilities / context",
                "text": "The club's stated purpose is to foster enduring connections among graduates and enable alumni to stay engaged, share experiences and collaborate."
            }
        ],
        "activities": [
            "Alumni interaction",
            "experience sharing",
            "engagement",
            "collaboration",
            "networking."
        ],
        "handbook_pages": [
            41
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    41
                ]
            }
        ],
        "department_note": "Social Club"
    },
    "emergex": {
        "department": "Technical Club",
        "handbook_summary": "EmergeX brings together students interested in emerging technologies including AI, Machine Learning, IoT, Data Science and Biotechnology.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "EmergeX brings together students interested in emerging technologies including AI, Machine Learning, IoT, Data Science and Biotechnology."
            },
            {
                "label": "Activities / focus",
                "text": "AI; Machine Learning; IoT; Data Science; Biotechnology; workshops; projects; events."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes workshops, projects and events aimed at learning and working with emerging technologies."
            }
        ],
        "activities": [
            "AI",
            "Machine Learning",
            "IoT",
            "Data Science",
            "Biotechnology",
            "workshops",
            "projects",
            "events."
        ],
        "handbook_pages": [
            42
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    42
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "codechef-niet": {
        "department": "Technical Club",
        "handbook_summary": "CodeChef NIET Chapter presents coding as a tool for problem-solving, creativity and expressing ideas through solutions.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "CodeChef NIET Chapter presents coding as a tool for problem-solving, creativity and expressing ideas through solutions."
            },
            {
                "label": "Activities / focus",
                "text": "Coding; problem-solving; creativity; solution building."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook's description emphasises coding as a powerful tool for problem-solving and creative solution building."
            }
        ],
        "activities": [
            "Coding",
            "problem-solving",
            "creativity",
            "solution building."
        ],
        "handbook_pages": [
            42
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    42
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "signodes": {
        "department": "Technical Club",
        "handbook_summary": "Signodes is NIET's IoT Club, created to encourage students to learn Internet of Things and related domains.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Signodes is NIET's IoT Club, created to encourage students to learn Internet of Things and related domains."
            },
            {
                "label": "Activities / focus",
                "text": "IoT; related technologies; skills development; peer-to-peer learning."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says the club develops IoT skills and knowledge, explores related domains and facilitates peer learning."
            }
        ],
        "activities": [
            "IoT",
            "related technologies",
            "skills development",
            "peer-to-peer learning."
        ],
        "handbook_pages": [
            42
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    42
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "aerobots": {
        "department": "Technical Club",
        "handbook_summary": "Aerobots Club focuses on designing, constructing and operating robotic devices and empowers students to innovate with drones and robots.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Aerobots Club focuses on designing, constructing and operating robotic devices and empowers students to innovate with drones and robots."
            },
            {
                "label": "Activities / focus",
                "text": "Robotics; drones; robot design; construction; operation; hands-on innovation."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says the club provides advanced technology, tools and resources to help students become capable of innovating."
            }
        ],
        "activities": [
            "Robotics",
            "drones",
            "robot design",
            "construction",
            "operation",
            "hands-on innovation."
        ],
        "handbook_pages": [
            42
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    42
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "reboot": {
        "department": "Technical Club",
        "handbook_summary": "Reboot: CodeEncoder is a technical community focused on innovation, technical expertise and emerging technology.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Reboot: CodeEncoder is a technical community focused on innovation, technical expertise and emerging technology."
            },
            {
                "label": "Activities / focus",
                "text": "Innovation; STEM; collaboration; technical skills; creativity; emerging technology."
            },
            {
                "label": "Facilities / context",
                "text": "Its stated mission is to foster innovation, creativity and technical excellence and help students become technology leaders."
            }
        ],
        "activities": [
            "Innovation",
            "STEM",
            "collaboration",
            "technical skills",
            "creativity",
            "emerging technology."
        ],
        "handbook_pages": [
            42
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    42
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "pronetix": {
        "department": "Technical Club",
        "handbook_summary": "ProNetiX enhances technical skills and logical thinking through workshops, hands-on activities, problem-solving challenges and industry interaction.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "ProNetiX enhances technical skills and logical thinking through workshops, hands-on activities, problem-solving challenges and industry interaction."
            },
            {
                "label": "Activities / focus",
                "text": "Technical skills; logical thinking; workshops; hands-on activities; problem-solving; guest lectures; outreach; networking."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook also mentions community outreach and networking events as part of its supportive environment."
            }
        ],
        "activities": [
            "Technical skills",
            "logical thinking",
            "workshops",
            "hands-on activities",
            "problem-solving",
            "guest lectures",
            "outreach",
            "networking."
        ],
        "handbook_pages": [
            42
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    42
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "iste": {
        "department": "Technical Club",
        "handbook_summary": "ISTE is the NIET Student Chapter of the Indian Society for Technical Education, focused on technical education and professional skills.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "ISTE is the NIET Student Chapter of the Indian Society for Technical Education, focused on technical education and professional skills."
            },
            {
                "label": "Activities / focus",
                "text": "Technical education; professional skills; seminars; workshops; collaborative projects; innovation; problem-solving; leadership."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says ISTE prepares students for careers in engineering and technology through seminars, workshops and projects."
            }
        ],
        "activities": [
            "Technical education",
            "professional skills",
            "seminars",
            "workshops",
            "collaborative projects",
            "innovation",
            "problem-solving",
            "leadership."
        ],
        "handbook_pages": [
            43
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "technocrafts": {
        "department": "Technical Club",
        "handbook_summary": "Technocrafts is an IT Department student club for technical events.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Technocrafts is an IT Department student club for technical events."
            },
            {
                "label": "Activities / focus",
                "text": "IT; technical events; departmental activities."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook identifies it specifically as a club by IT Department students."
            }
        ],
        "activities": [
            "IT",
            "technical events",
            "departmental activities."
        ],
        "handbook_pages": [
            43
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "codetronics": {
        "department": "Technical Club",
        "handbook_summary": "CodeTronics is an Electronics and Communication Engineering club focused on departmental technical events.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "CodeTronics is an Electronics and Communication Engineering club focused on departmental technical events."
            },
            {
                "label": "Activities / focus",
                "text": "ECE; electronics; communication engineering; technical events."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook identifies CodeTronics as an ECE club for technical events of the department."
            }
        ],
        "activities": [
            "ECE",
            "electronics",
            "communication engineering",
            "technical events."
        ],
        "handbook_pages": [
            43
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "iete": {
        "department": "Technical Club",
        "handbook_summary": "IETE Students' Forum is the NIET Student Chapter of the Institution of Electronics and Telecommunication Engineers.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "IETE Students' Forum is the NIET Student Chapter of the Institution of Electronics and Telecommunication Engineers."
            },
            {
                "label": "Activities / focus",
                "text": "Electronics; telecommunications; technical workshops; seminars; hands-on projects; industry interaction."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says the chapter advances knowledge in electronics and telecommunications and connects students with industry experts."
            }
        ],
        "activities": [
            "Electronics",
            "telecommunications",
            "technical workshops",
            "seminars",
            "hands-on projects",
            "industry interaction."
        ],
        "handbook_pages": [
            43
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "gdsc": {
        "department": "Technical Club",
        "handbook_summary": "GDSC is the Google Developer Student Club programme at NIET, focused on learning and practising mobile and web development and Google technologies.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "GDSC is the Google Developer Student Club programme at NIET, focused on learning and practising mobile and web development and Google technologies."
            },
            {
                "label": "Activities / focus",
                "text": "Mobile development; web development; Google technologies; practical learning; community; professional networking."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes practical experience, Google technologies and connections with like-minded students and professionals."
            }
        ],
        "activities": [
            "Mobile development",
            "web development",
            "Google technologies",
            "practical learning",
            "community",
            "professional networking."
        ],
        "handbook_pages": [
            43
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "geeksforgeeks": {
        "department": "Technical Club",
        "handbook_summary": "GeeksforGeeks NIET Chapter is a university-based community for students interested in Computer Science and other core technical competencies.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "GeeksforGeeks NIET Chapter is a university-based community for students interested in Computer Science and other core technical competencies."
            },
            {
                "label": "Activities / focus",
                "text": "Computer Science; core technical skills; peer learning; solution building; technology trends."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes peer-to-peer learning and building effective, optimised solutions for local businesses and the community."
            }
        ],
        "activities": [
            "Computer Science",
            "core technical skills",
            "peer learning",
            "solution building",
            "technology trends."
        ],
        "handbook_pages": [
            43
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "cloudshastra": {
        "department": "Technical Club",
        "handbook_summary": "CloudShastra is a CS departmental club focused on cloud computing and current technological advancements.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "CloudShastra is a CS departmental club focused on cloud computing and current technological advancements."
            },
            {
                "label": "Activities / focus",
                "text": "Cloud computing; cloud architecture; development challenges; tech competitions; tech talks; industry interaction."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes cloud architecture design and development challenges, trending tech competitions and talks with industry experts."
            }
        ],
        "activities": [
            "Cloud computing",
            "cloud architecture",
            "development challenges",
            "tech competitions",
            "tech talks",
            "industry interaction."
        ],
        "handbook_pages": [
            43,
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    43,
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "metaverse": {
        "department": "Technical Club",
        "handbook_summary": "The Metaverse Club at NIET Greater Noida explores AR, VR and MR and develops immersive technology skills.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "The Metaverse Club at NIET Greater Noida explores AR, VR and MR and develops immersive technology skills."
            },
            {
                "label": "Activities / focus",
                "text": "AR; VR; MR; immersive technology; hands-on projects; collaborative learning; digital interaction."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes hands-on projects and collaborative learning around immersive technologies."
            }
        ],
        "activities": [
            "AR",
            "VR",
            "MR",
            "immersive technology",
            "hands-on projects",
            "collaborative learning",
            "digital interaction."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "design-thinkers": {
        "department": "Technical Club",
        "handbook_summary": "Design Thinkers Club is a hub for creative minds, problem-solvers and future leaders who tackle real-world challenges using design thinking.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Design Thinkers Club is a hub for creative minds, problem-solvers and future leaders who tackle real-world challenges using design thinking."
            },
            {
                "label": "Activities / focus",
                "text": "Design thinking; creative problem-solving; real-world challenges; collaboration; innovation."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook emphasises collaboration and bold ideas to drive positive change."
            }
        ],
        "activities": [
            "Design thinking",
            "creative problem-solving",
            "real-world challenges",
            "collaboration",
            "innovation."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "cyber-invaders": {
        "department": "Technical Club",
        "handbook_summary": "CyberInvaders is NIET's cybersecurity club, focused on digital security knowledge and practical cybersecurity skills.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "CyberInvaders is NIET's cybersecurity club, focused on digital security knowledge and practical cybersecurity skills."
            },
            {
                "label": "Activities / focus",
                "text": "Cybersecurity; ethical hacking; threat analysis; security defence; workshops; hackathons; training."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook lists workshops, hackathons and training sessions for cybersecurity expertise."
            }
        ],
        "activities": [
            "Cybersecurity",
            "ethical hacking",
            "threat analysis",
            "security defence",
            "workshops",
            "hackathons",
            "training."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "innominds": {
        "department": "Technical Club",
        "handbook_summary": "InnoMinds is the CS department's tech club, focused on innovation, creativity and emerging technology.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "InnoMinds is the CS department's tech club, focused on innovation, creativity and emerging technology."
            },
            {
                "label": "Activities / focus",
                "text": "Emerging technology; innovation; talk shows; designing; collaboration."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes it as a CS department tech club exploring cutting-edge technology and designing."
            }
        ],
        "activities": [
            "Emerging technology",
            "innovation",
            "talk shows",
            "designing",
            "collaboration."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "csi": {
        "department": "Technical Club",
        "handbook_summary": "CSI Students Chapter is the NIET Student Chapter of the Computer Society of India, connecting students with a wider technology professional network.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "CSI Students Chapter is the NIET Student Chapter of the Computer Society of India, connecting students with a wider technology professional network."
            },
            {
                "label": "Activities / focus",
                "text": "Software development; computing; IT innovation; workshops; hackathons; industry collaboration."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says CSI provides resources and events and connects students with a nationwide network of tech professionals."
            }
        ],
        "activities": [
            "Software development",
            "computing",
            "IT innovation",
            "workshops",
            "hackathons",
            "industry collaboration."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "ekume": {
        "department": "Technical Club",
        "handbook_summary": "Ekume is a departmental club of CSE-R that organises technical events mapped to trending technologies.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Ekume is a departmental club of CSE-R that organises technical events mapped to trending technologies."
            },
            {
                "label": "Activities / focus",
                "text": "CSE-R; technical events; emerging technology; practical application."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says its events are mapped with latest technology so students can apply learning to practical settings."
            }
        ],
        "activities": [
            "CSE-R",
            "technical events",
            "emerging technology",
            "practical application."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "pratibimba": {
        "department": "Technical Club",
        "handbook_summary": "PratibiMBA is NIET's core business club focused on HR, Finance, Marketing and Economics.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "PratibiMBA is NIET's core business club focused on HR, Finance, Marketing and Economics."
            },
            {
                "label": "Activities / focus",
                "text": "HR; Finance; Marketing; Economics; case studies; simulations; expert sessions; strategic thinking."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes real-world skill development through case studies, simulations and expert sessions."
            }
        ],
        "activities": [
            "HR",
            "Finance",
            "Marketing",
            "Economics",
            "case studies",
            "simulations",
            "expert sessions",
            "strategic thinking."
        ],
        "handbook_pages": [
            44
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "nexus": {
        "department": "Technical Club",
        "handbook_summary": "NEXUS is NIET's AI-focused club, where students explore artificial intelligence and machine learning.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "NEXUS is NIET's AI-focused club, where students explore artificial intelligence and machine learning."
            },
            {
                "label": "Activities / focus",
                "text": "AI; Machine Learning; AI applications; algorithms; workshops; projects; expert talks; innovation."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook describes workshops, projects and expert talks around AI applications, algorithms and innovations."
            }
        ],
        "activities": [
            "AI",
            "Machine Learning",
            "AI applications",
            "algorithms",
            "workshops",
            "projects",
            "expert talks",
            "innovation."
        ],
        "handbook_pages": [
            44,
            45
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    44,
                    45
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "tech-entrepreneurship-collaboration": {
        "department": "Technical Club",
        "handbook_summary": "Tech Entrepreneurship and Collaboration Club is a hub for aspiring entrepreneurs and innovators, focused on turning ideas into viable ventures.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "Tech Entrepreneurship and Collaboration Club is a hub for aspiring entrepreneurs and innovators, focused on turning ideas into viable ventures."
            },
            {
                "label": "Activities / focus",
                "text": "Entrepreneurship; mentorship; networking; collaborative projects; tech-driven solutions; startup culture."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says the club supports mentorship, networking and collaborative projects around technology entrepreneurship."
            }
        ],
        "activities": [
            "Entrepreneurship",
            "mentorship",
            "networking",
            "collaborative projects",
            "tech-driven solutions",
            "startup culture."
        ],
        "handbook_pages": [
            45
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    45
                ]
            }
        ],
        "department_note": "Technical Club"
    },
    "the-stage": {
        "department": "Technical Club",
        "handbook_summary": "The Stage is a personality-development club focused on interpersonal skills, confidence, creative expression and holistic growth.",
        "handbook_facts": [
            {
                "label": "What NIET says",
                "text": "The Stage is a personality-development club focused on interpersonal skills, confidence, creative expression and holistic growth."
            },
            {
                "label": "Activities / focus",
                "text": "Interpersonal skills; confidence; impromptu speaking; workshops; personality development; creative expression; art forms."
            },
            {
                "label": "Facilities / context",
                "text": "The handbook says The Stage organises impromptu speaking sessions and personality-carving workshops."
            }
        ],
        "activities": [
            "Interpersonal skills",
            "confidence",
            "impromptu speaking",
            "workshops",
            "personality development",
            "creative expression",
            "art forms."
        ],
        "handbook_pages": [
            45
        ],
        "sources": [
            {
                "type": "pdf",
                "label": "NIET Student's Handbook — Clubs of NIET",
                "url": "https://www.niet.co.in/assets/frontend/pdf/NIET-Students-Handbook.pdf",
                "supports": [
                    "identity",
                    "category",
                    "description",
                    "activities",
                    "facilities",
                    "history",
                    "club_structure"
                ],
                "preview": True,
                "pages": [
                    45
                ]
            }
        ],
        "department_note": "Technical Club"
    }
}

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
    # Club-specific local assets live in profile.json so deployment does not depend on external image hosts.
    handbook = HANDBOOK_CLUB_DETAILS.get(club.get("slug", ""), {})
    handbook_context = list(HANDBOOK_CLUB_CONTEXT.get("all", []))
    handbook_context.extend(HANDBOOK_CLUB_CONTEXT.get(handbook.get("department_note", ""), []))
    merged = {**handbook, **overrides, "handbook_context": handbook_context}
    # Preserve handbook facts/sources that were already curated per club, while
    # allowing the individual profile file to remain the higher-priority layer.
    if handbook.get("handbook_facts") and overrides.get("handbook_facts"):
        merged["handbook_facts"] = overrides["handbook_facts"]
    if handbook.get("sources") and overrides.get("sources"):
        merged["sources"] = overrides["sources"]
    if handbook.get("activities") and overrides.get("activities"):
        merged["activities"] = overrides["activities"]
    club = {**club, **merged}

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
        "images": list(club.get("images", [])),
        "achievements": list(club.get("achievements", [])),
        "historical_leadership": list(club.get("historical_leadership", [])),
        "historical_notes": list(club.get("historical_notes", [])),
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
        "assets": dict(club.get("assets", {})),
    }


def _discovered_clubs():
    """Return profile-backed clubs discovered outside the static baseline."""
    known = {club.get("slug") for club in CLUBS}
    discovered = []
    if not CLUB_DATA_DIR.exists():
        return discovered
    for profile_path in sorted(CLUB_DATA_DIR.glob("*/profile.json")):
        slug = profile_path.parent.name
        if slug in known:
            continue
        data = _load_club_overrides(slug)
        if not data.get("name"):
            continue
        discovered.append({
            "slug": slug,
            "name": data["name"],
            "category": data.get("category", data.get("scope", "Student Club").replace("_", " ").title()),
            "mark": data.get("mark", (data["name"][:1] or "C").upper()),
            "description": data.get("description", data.get("handbook_summary", "Officially documented NIET student community.")),
        })
    return discovered


def get_clubs():
    """Return the baseline directory plus profile-backed official discoveries."""
    return [_with_source(club) for club in [*CLUBS, *_discovered_clubs()]]


def get_club(slug):
    """Return a published club by slug, or None when it does not exist."""
    normalized = str(slug or "").strip().lower()
    club = next(
        (club for club in [*CLUBS, *_discovered_clubs()] if club.get("slug") == normalized),
        None,
    )
    return _with_source(club) if club else None
