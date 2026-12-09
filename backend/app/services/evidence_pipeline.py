import os
from app.services.verification import verify
from app.services.stance_model import configured_stance_engine
from app.services.evidence_cache import connection,cached_discovery
from app.services.evidence_search import discover,SearxProvider,BraveProvider
from app.services.evidence_retrieval import FactCheckProvider,retrieve,rank
from app.services.claim_similarity import encoder

def configured_providers():
    providers=[]
    for env,cls in (("SEARXNG_URL",SearxProvider),("BRAVE_SEARCH_KEY",BraveProvider),("FACT_CHECK_API_KEY",FactCheckProvider)):
        if os.getenv(env):
            providers.append(cls(os.environ[env]))
    return providers

def pipeline(claim,providers=None,model=None):
    providers=configured_providers() if providers is None else providers
    with connection() as cache:
        discovery=cached_discovery(cache,claim,providers,discover)
    records=retrieve(discovery["hits"])
    if model is None and os.getenv("CLAIM_ENCODER_PATH"):
        model=encoder()
    ranked=rank(claim,records,model)
    return {"search_status":discovery["status"],"search_runs":discovery["runs"],"records":records,"ranked":ranked,"assessment":verify(claim,ranked,configured_stance_engine())}
