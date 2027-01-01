from __future__ import annotations
import keyword, re
from pathlib import Path
from jinja2 import Environment, BaseLoader

TYPE_MAP = {"integer": "Integer", "string": "String", "float": "Float", "boolean": "Boolean", "text": "Text"}
PY_TYPE_MAP = {"integer": "int", "string": "str", "float": "float", "boolean": "bool", "text": "str"}

def snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()

def safe_identifier(value: str) -> str:
    if not value.isidentifier() or keyword.iskeyword(value):
        raise ValueError(f"Unsafe Python identifier: {value}")
    return value

class FastAPIAdapter:
    framework = "fastapi"

    def validate(self, specification: dict) -> None:
        if specification.get("api", {}).get("framework") != self.framework:
            raise ValueError("FastAPI adapter only supports framework='fastapi'")
        for entity in specification.get("entities", []):
            safe_identifier(entity["name"])
            for field in entity["fields"]:
                safe_identifier(field["name"])

    def get_template_info(self) -> dict:
        return {"id": "fastapi", "framework": "FastAPI", "version": "1", "description": "FastAPI + SQLAlchemy + SQLite CRUD API"}

    def generate(self, specification: dict, output_dir: Path) -> dict:
        self.validate(specification)
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        app = output_dir / "app"
        (app / "routers").mkdir(parents=True, exist_ok=True)
        (app / "models").mkdir(parents=True, exist_ok=True)
        (app / "schemas").mkdir(parents=True, exist_ok=True)
        (output_dir / "tests").mkdir(exist_ok=True)
        env = Environment(loader=BaseLoader(), autoescape=False, keep_trailing_newline=True)
        prefix = specification.get("api", {}).get("prefix", "/api/v1").rstrip("/")
        db_name = specification.get("database", {}).get("name", "app.db")
        (app / "database.py").write_text(env.from_string(DATABASE_TEMPLATE).render(db_name=db_name), encoding="utf-8")
        (app / "main.py").write_text(env.from_string(MAIN_TEMPLATE).render(prefix=prefix, entities=[{"name": e["name"], "module": snake(e["name"])} for e in specification["entities"]]), encoding="utf-8")
        (app / "__init__.py").write_text("", encoding="utf-8")
        (app / "models" / "__init__.py").write_text("", encoding="utf-8")
        (app / "schemas" / "__init__.py").write_text("", encoding="utf-8")
        (app / "routers" / "__init__.py").write_text("", encoding="utf-8")
        for entity in specification["entities"]:
            name, module = entity["name"], snake(entity["name"])
            fields = entity["fields"]
            context = {"name": name, "module": module, "fields": fields,
                       "columns": [{**f, "sql_type": TYPE_MAP[f["type"]], "py_type": PY_TYPE_MAP[f["type"]]} for f in fields],
                       "writable": [f for f in fields if not f.get("primary_key")],
                       "pk": next(f for f in fields if f.get("primary_key"))}
            (app / "models" / f"{module}.py").write_text(env.from_string(MODEL_TEMPLATE).render(**context), encoding="utf-8")
            (app / "schemas" / f"{module}.py").write_text(env.from_string(SCHEMA_TEMPLATE).render(**context), encoding="utf-8")
            (app / "routers" / f"{module}.py").write_text(env.from_string(ROUTER_TEMPLATE).render(**context, prefix=prefix), encoding="utf-8")
        files = {
            "requirements.txt": REQUIREMENTS,
            ".env.example": f"DATABASE_URL=sqlite:///./{db_name}\n",
            "run.cmd": "@echo off\ncall .venv\\Scripts\\activate\nuvicorn app.main:app --reload\n",
            "run.ps1": ".\\.venv\\Scripts\\Activate.ps1\nuvicorn app.main:app --reload\n",
            "install.cmd": "@echo off\npy -3 -m venv .venv\ncall .venv\\Scripts\\activate\npython -m pip install --upgrade pip\npip install -r requirements.txt\n",
            "install.ps1": "py -3 -m venv .venv\n.\\.venv\\Scripts\\Activate.ps1\npython -m pip install --upgrade pip\npip install -r requirements.txt\n",
            "README.md": README_TEMPLATE,
            "tests/test_health.py": "from fastapi.testclient import TestClient\nfrom app.main import app\n\ndef test_health():\n    response = TestClient(app).get('/health')\n    assert response.status_code == 200\n    assert response.json()['status'] == 'ok'\n"
        }
        for relative, content in files.items():
            path = output_dir / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return {"success": True, "output_dir": str(output_dir), "files_created": sum(1 for p in output_dir.rglob('*') if p.is_file()), "framework": self.framework}

DATABASE_TEMPLATE = '''from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./{{ db_name }}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''
MAIN_TEMPLATE = '''from fastapi import FastAPI
from app.database import Base, engine
{% for entity in entities %}from app.routers import {{ entity.module }} as {{ entity.module }}_router
{% endfor %}
Base.metadata.create_all(bind=engine)
app = FastAPI(title="Generated API", version="1.0.0", description="Generated by Universal JSON AI Harness API Factory")
app.get("/health")(lambda: {"status": "ok"})
{% for entity in entities %}app.include_router({{ entity.module }}_router.router, prefix="{{ prefix }}")
{% endfor %}
'''
MODEL_TEMPLATE = '''from sqlalchemy import Column, {{ columns|map(attribute='sql_type')|unique|join(', ') }}
from app.database import Base

class {{ name }}(Base):
    __tablename__ = "{{ module }}"
{% for f in columns %}    {{ f.name }} = Column({{ f.sql_type }}{% if f.type == 'string' %}(255){% endif %}{% if f.primary_key %}, primary_key=True{% endif %}{% if f.unique %}, unique=True{% endif %}{% if f.required and not f.primary_key %}, nullable=False{% endif %})
{% endfor %}'''
SCHEMA_TEMPLATE = '''from pydantic import BaseModel, ConfigDict
class {{ name }}Base(BaseModel):
{% for f in writable %}    {{ f.name }}: {{ {'integer':'int','string':'str','float':'float','boolean':'bool','text':'str'}[f.type] }}{% if not f.required %} | None = None{% endif %}
{% endfor %}
class {{ name }}Create({{ name }}Base):
    pass

class {{ name }}Read({{ name }}Base):
    model_config = ConfigDict(from_attributes=True)
    {{ pk.name }}: {{ {'integer':'int','string':'str','float':'float','boolean':'bool','text':'str'}[pk.type] }}
'''
ROUTER_TEMPLATE = '''from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.{{ module }} import {{ name }}
from app.schemas.{{ module }} import {{ name }}Create, {{ name }}Read

router = APIRouter(prefix="/{{ module }}s", tags=["{{ name }}"])

@router.post("/", response_model={{ name }}Read)
def create_item(payload: {{ name }}Create, db: Session = Depends(get_db)):
    item = {{ name }}(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.get("/", response_model=list[{{ name }}Read])
def list_items(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query({{ name }}).offset(skip).limit(min(limit, 500)).all()

@router.get("/{item_id}", response_model={{ name }}Read)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query({{ name }}).filter({{ name }}.{{ pk.name }} == item_id).first()
    if item is None: raise HTTPException(status_code=404, detail="Item not found")
    return item

@router.put("/{item_id}", response_model={{ name }}Read)
def update_item(item_id: int, payload: {{ name }}Create, db: Session = Depends(get_db)):
    item = db.query({{ name }}).filter({{ name }}.{{ pk.name }} == item_id).first()
    if item is None: raise HTTPException(status_code=404, detail="Item not found")
    for key, value in payload.model_dump().items(): setattr(item, key, value)
    db.commit(); db.refresh(item)
    return item

@router.delete("/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query({{ name }}).filter({{ name }}.{{ pk.name }} == item_id).first()
    if item is None: raise HTTPException(status_code=404, detail="Item not found")
    db.delete(item); db.commit()
    return {"deleted": True}
'''
REQUIREMENTS = "fastapi>=0.110,<1\nuvicorn[standard]>=0.27,<1\nSQLAlchemy>=2.0,<3\npydantic>=2.6,<3\npytest>=8,<9\nhttpx>=0.27,<1\n"
README_TEMPLATE = '''# Generated API Project

This project is standalone. It does not require Universal JSON AI Harness after generation.

## Windows
1. Run `install.cmd` (or `install.ps1`).
2. Run `run.cmd` (or `run.ps1`).

## Linux / macOS
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Health: http://127.0.0.1:8000/health
- OpenAPI docs: http://127.0.0.1:8000/docs
- SQLite database is created automatically on first start.
'''
