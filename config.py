import os
from dotenv import load_dotenv

load_dotenv()

# Target companies
PHARMA_COMPANIES = [
    "Otsuka", "Takeda", "Biogen", "UCB",
    "Jazz Pharmaceuticals", "Eisai", "Teva", "SK Biopharm"
]

# Target indications (Korean & English)
INDICATIONS = {
    "epilepsy": ["뇌전증", "epilepsy", "seizure", "간질", "antiepileptic", "anticonvulsant", "focal seizure", "generalized seizure"],
    "parkinsons": ["파킨슨", "Parkinson's", "Parkinson disease", "PD", "dopamine", "levodopa", "tremor", "bradykinesia"],
    "alzheimers": ["알츠하이머", "Alzheimer's", "Alzheimer disease", "AD", "dementia", "치매", "cognitive decline", "amyloid", "tau protein"],
    "sleep_disorders": ["수면장애", "sleep disorder", "insomnia", "narcolepsy", "불면증", "기면증", "hypersomnia", "sleep apnea", "excessive daytime sleepiness", "EDS"],
    "psychiatric": ["정신과", "psychiatric", "depression", "schizophrenia", "bipolar", "우울증", "조현병", "양극성장애", "major depressive disorder", "MDD", "antidepressant", "antipsychotic", "psychosis"],
    "adhd": ["주의력결핍", "ADHD", "attention deficit", "hyperactivity", "과잉행동", "methylphenidate", "stimulant", "amphetamine", "dextroamphetamine", "atomoxetine", "lisdexamfetamine", "Vyvanse", "Adderall", "Ritalin", "executive function", "impulsivity", "inattention"],
    "anxiety_disorders": ["불안장애", "anxiety disorder", "GAD", "generalized anxiety", "panic disorder", "공황장애", "social anxiety", "anxiolytic", "benzodiazepine", "SSRI", "SNRI", "buspirone", "lorazepam", "alprazolam", "Xanax", "selective serotonin", "panic attack"],
    "cns_general": ["CNS", "central nervous system", "중추신경계", "blood-brain barrier", "BBB", "CNS penetration", "neuroimaging", "biomarker", "disease-modifying", "neuroprotection", "neurotransmitter"]
}

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_CHANNEL_ID = os.getenv("SLACK_CHANNEL_ID")

# LLM Settings
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4-turbo-preview")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./pharma_news.db")

# News sources
NEWS_SOURCES = {
    "rss_feeds": [
        # General pharma news
        "https://www.biopharmadive.com/feeds/news/",
        "https://www.fiercepharma.com/rss",
        "https://www.genengnews.com/feed/",
        "https://www.pharmaceutical-technology.com/feed/",
        "https://www.pharmatimes.com/feed",
        "https://www.bio-itworld.com/rss/all.aspx",
        "https://www.pharmalive.com/feed/",
        "https://www.biopharma-reporter.com/RSS",
        "https://www.outsourcing-pharma.com/RSS",
        "https://www.raps.org/RSS",
        "https://www.fiercebiotech.com/rss",
        "https://www.drugdiscoverynews.com/feed",

        # Neurology/psychiatry focused
        "https://www.neurologylive.com/rss",
        "https://www.psychiatryadvisor.com/feed/",
        "https://www.psychiatrictimes.com/rss",
        "https://www.medscape.com/neurology/rss",
        "https://practicalneurology.com/feed",
        "https://www.aan.com/rss",
        "https://www.neurologyadvisor.com/feed/",

        # Clinical trials
        "https://www.clinicaltrialsarena.com/feed/",
        "https://www.centerwatch.com/rss/",
        "https://clinicaltrials.gov/rss/",

        # Medical/Scientific
        "https://www.sciencedaily.com/rss/health_medicine/alzheimers.xml",
        "https://www.sciencedaily.com/rss/health_medicine/parkinsons.xml",
        "https://www.sciencedaily.com/rss/mind_brain.xml",
        "https://www.medicalnewstoday.com/rss",

        # FDA news
        "https://www.fda.gov/about-fda/contact-fda/stay-connected/rss-feeds/fdas-drug-safety-communications/rss.xml",
        "https://www.fda.gov/about-fda/contact-fda/stay-connected/rss-feeds/fdas-drug-approvals/rss.xml",

        # Industry news
        "https://www.europeanpharmaceuticalreview.com/feed/",
        "https://www.drugdiscoverytrends.com/feed/",
        "https://www.biospectrumasia.com/rss/news.xml",

        # Additional pharma & biotech
        "https://www.bioworld.com/rss",
        "https://www.biocentury.com/rss",
        "https://www.scrip.pharmaintelligence.informa.com/rss",
        "https://www.bioprocessonline.com/rss",
        "https://www.bioprocessintl.com/feed/",

        # Drug development & discovery
        "https://www.drug-dev.com/feed/",
        "https://www.ddw-online.com/feed/",
        "https://www.nature.com/nrd.rss",
        "https://www.nature.com/subjects/neuroscience.rss",

        # Neuroscience specific
        "https://www.alzforum.org/rss.xml",
        "https://www.neurology.org/rss/current.xml",
        "https://www.thelancet.com/rssfeed/neurology_current.xml",
        "https://www.frontiersin.org/neuroscience/rss",

        # Mental health & psychiatry
        "https://www.psychiatry.org/rss",
        "https://www.psychcongress.com/rss",
        "https://www.moodysclinic.com/blog/rss.xml",

        # Regulatory & market access
        "https://www.pmlive.com/rss/pmlive_news",
        "https://www.firstwordpharma.com/rss",
    ],
    "company_urls": {
        "Otsuka": "https://www.otsuka.co.jp/en/company/newsreleases/",
        "Takeda": "https://www.takeda.com/newsroom/",
        "Biogen": "https://investors.biogen.com/news/news-releases",
        "UCB": "https://www.ucb.com/stories-media/Press-Releases",
        "Jazz": "https://investor.jazzpharma.com/news",
        "Eisai": "https://www.eisai.com/news/2024/index.html",
        "Teva": "https://ir.tevapharm.com/news-and-events/press-releases/default.aspx",
        "SK Biopharm": "https://www.skbp.com/eng/news"
    }
}

# Vector DB settings
CHROMA_PERSIST_DIR = "./chroma_db"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Scraping settings
MAX_NEWS_AGE_DAYS = 7  # Only fetch news from last 7 days
SCRAPE_INTERVAL_HOURS = 6  # Run every 6 hours
