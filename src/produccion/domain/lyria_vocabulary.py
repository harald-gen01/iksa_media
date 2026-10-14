"""Vocabulario cerrado de géneros y ánimos para pedir música a Lyria.

Copiado de las guías oficiales de prompts de Lyria, revisadas el 2026-10-14:
- AI Studio: https://aistudio.google.com/docs/lyria-prompt-guide
- Google Cloud: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/music/
  music-gen-prompt-guide
El motor no consulta internet al correr: ampliar la lista exige revisar la guía y
citarla aquí.
"""

# Las listas conservan la agrupación de la guía en vez de un valor por línea.
# fmt: off
# AI Studio, «Genres», en el orden y agrupación de la guía.
AI_STUDIO_GENRES = (
    # Electronic & Dance
    "Acid House", "Breakbeat", "Chillout", "Chiptune", "Deep House", "Drum & Bass",
    "Dubstep", "EDM", "Electro Swing", "Glitch Hop", "Hyperpop", "Minimal Techno",
    "Moombahton", "Psytrance", "Synthpop", "Techno", "Trance", "Trip Hop", "Vaporwave",
    # Hip-Hop & R&B
    "808 Hip Hop", "Boom-Bap", "Contemporary R&B", "G-funk", "Grime", "Lo-Fi Hip Hop",
    "Neo-Soul", "New Jack Swing", "Trap Beat",
    # Rock & Alternative
    "Alternative Country", "Blues Rock", "Classic Rock", "Funk Metal", "Garage Rock",
    "Indie Folk", "Indie Pop", "Post-Punk", "60s Psychedelic Rock", "Shoegaze", "Surf Rock",
    # Jazz, Soul & Funk
    "Acid Jazz", "Afrobeat", "Bossa Nova", "Disco Funk", "Funk", "Jazz Fusion", "Latin Jazz",
    # Folk & Traditional
    "Bengal Baul", "Bhangra", "Bluegrass", "Celtic Folk", "Cumbia", "Indian Classical",
    "Irish Folk", "Merengue", "Polka", "Reggae", "Reggaeton", "Renaissance Music", "Salsa",
    # Classical & Acoustic
    "Baroque", "Orchestral Score", "Piano Ballad",
)
# Google Cloud, géneros que la guía nombra y AI Studio no tiene con ese nombre.
CLOUD_GENRES = ("Cinematic", "Ambient", "Classical", "Electronic")
GENRES = AI_STUDIO_GENRES + CLOUD_GENRES

# AI Studio, «Moods and atmosphere».
AI_STUDIO_MOODS = (
    "Ambient", "Bright", "Chill", "Dark", "Dreamy", "Emotional", "Ethereal", "Euphoric",
    "Funky", "Groovy", "Melancholic", "Nostalgic", "Ominous", "Psychedelic", "Relaxed",
    "Soulful", "Triumphant", "Upbeat", "Whimsical",
)
# Google Cloud, ánimos que la guía nombra («tense and suspenseful» son dos).
CLOUD_MOODS = ("Energetic", "Peaceful", "Tense", "Suspenseful")
MOODS = AI_STUDIO_MOODS + CLOUD_MOODS
# fmt: on

INTENSITIES = ("low", "medium", "high")
