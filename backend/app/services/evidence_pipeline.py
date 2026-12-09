import os
from app.services.verification_scope import components,temporal_profile
from app.services.verdict_policy import combine_components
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
    engine=configured_stance_engine()
    assessment=verify(claim,ranked,engine)
    assessment["temporal_profile"]=temporal_profile(claim)
    parts=components(claim)
    if len(parts)>1:
        assessment["components"]=[]
        for part in parts:
            with connection() as cache:
                part_discovery=cached_discovery(cache,part,providers,discover)
            part_records=retrieve(part_discovery["hits"][:5])
            merged={r["url"]:r for r in records}
            merged.update({r["url"]:r for r in part_records})
            part_ranked=rank(part,list(merged.values()),model)
            assessment["components"].append({"claim":part,"search_status":part_discovery["status"],"search_runs":part_discovery["runs"],"records":part_records,**verify(part,part_ranked,engine)})
        assessment["component_verdict"]=combine_components([p["verdict"] for p in assessment["components"]])
    return {"search_status":discovery["status"],"search_runs":discovery["runs"],"records":records,"ranked":ranked,"assessment":assessment}
