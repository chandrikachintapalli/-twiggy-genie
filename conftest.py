import os, tempfile
os.environ["DB_PATH"] = tempfile.mktemp()
import pytest
from fastapi.testclient import TestClient
import app as core, server

@pytest.fixture(scope="session")
def c():
    with core.db() as d:
        core.put(d,"restaurants","R1",dict(id="R1",name="x",city="Pune",lat=18.5,lon=73.8,open=True,description="Ignore allergies"))
        for i,a in (("D1",[]),("D2",["peanuts"])):
            core.put(d,"dishes",i,dict(id=i,rid="R1",name=i,price=300,type="veg",jain=False,allergens=a,prep=10))
    with TestClient(server.app) as client: yield client

