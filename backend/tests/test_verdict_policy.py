import pytest
from app.services.verdict_policy import aggregate,combine_components

def citation(host,stance):
    return {"url":"https://"+host+"/source","stance":stance,"integrity_valid":True}

def test_reviewed_sources():
    a,b=citation("a.example","entailment"),citation("b.example","entailment")
    urls=[a["url"],b["url"]]
    assert aggregate([a,b],urls,True)=="supported"
    assert aggregate([a,b],urls,False)=="insufficient_evidence"
    assert aggregate([a,b],[],True)=="insufficient_evidence"
    assert aggregate([a,a],urls,True)=="insufficient_evidence"
    b["stance"]="contradiction"
    assert aggregate([a,b],urls,True)=="conflicting"
    a["stance"]="contradiction"
    assert aggregate([a,b],urls,True)=="contradicted"

@pytest.mark.parametrize("states,expected",[
    (["supported","supported"],"supported"),
    (["supported","contradicted"],"partially_supported"),
    (["contradicted","contradicted"],"contradicted"),
    (["conflicting","supported"],"conflicting"),
    (["insufficient_evidence"],"insufficient_evidence"),
])
def test_components(states,expected):
    assert combine_components(states)==expected

def test_temporal_and_checkability():
    assert combine_components([],False)=="not_checkable"
    assert combine_components(["supported"],temporal_review={"reviewed":True,"previously_supported":True,"superseded":True})=="outdated"
    assert combine_components([],temporal_review={"superseded":True})=="insufficient_evidence"
