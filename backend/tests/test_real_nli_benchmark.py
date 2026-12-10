import os
import pytest
from app.services.calibration_report import evaluate
from app.services.stance_model import configured_stance_engine

CASES=[
("India became independent on 15 August 1947.","India gained independence in 1947.","entailment"),
("India became independent on 15 August 1947.","India gained independence in 1950.","contradiction"),
("The Pacific Ocean is larger than the Atlantic Ocean.","The Atlantic Ocean is larger than the Pacific Ocean.","contradiction"),
("The Pacific Ocean is larger than the Atlantic Ocean.","The Pacific Ocean is larger than the Atlantic Ocean.","entailment"),
("Python was first released in 1991.","Python was first released in 1991.","entailment"),
("Python was first released in 1991.","Python was first released in 2001.","contradiction"),
("Water freezes at zero degrees Celsius at standard pressure.","Water freezes at zero degrees Celsius at standard pressure.","entailment"),
("Water freezes at zero degrees Celsius at standard pressure.","Water freezes at 50 degrees Celsius at standard pressure.","contradiction"),
("The Moon orbits Earth.","The Moon has deposits of water ice.","neutral"),
("The Moon orbits Earth.","The price of rice rose last month.","neutral"),
("A report measured 100 participants in 2020.","The report measured 100 participants in 2021.","neutral"),
("A report measured 100 participants in 2020.","The report measured 100 participants in 2020.","entailment"),
]
@pytest.mark.skipif(not os.getenv("NLI_MODEL_PATH"),reason="Requires local models")
def test_challenge_set():
    engine=configured_stance_engine()
    scores=engine.predict([(p,h) for p,h,_ in CASES])
    correct=0
    for (p,h,label),score in zip(CASES,scores):
        predicted=max(score,key=score.get)
        correct+=predicted==label
        print({"claim":h,"expected":label,"predicted":predicted,"scores":score})
    print("Evaluation report:",evaluate([{"expected":label,"scores":score} for (_,_,label),score in zip(CASES,scores)]))
    print(f"Challenge set: {correct}/{len(CASES)}")
    assert correct>=10, "Provisional challenge-set acceptance threshold not met"
