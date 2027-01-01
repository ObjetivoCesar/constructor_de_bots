"""Prueba desechable con imágenes locales. No usa Compose, volúmenes del proyecto ni puertos publicados."""
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4


def isolated_test():
    import psycopg
    from psycopg.errors import InsufficientPrivilege
    from app.database import scoped_transaction
    from app.knowledge_graph import graph, publish, Publication

    def denied(error, operation):
        try:
            operation()
        except error:
            return
        raise AssertionError("Operación aceptada indebidamente")

    def session(company="a", product="p", role="editor"):
        return scoped_transaction(f"postgresql://{role}@127.0.0.1/postgres", company, product, channel)

    channel, editor = uuid4(), uuid4()
    item = Publication(request_id=uuid4(), subject="company", predicate="horario",
                       value="lunes", source_ref="prueba-1", reason="alta", expected_revision=0)
    with session() as (db, scope):
        assert graph(db, scope)["edges"] == []
        assert publish(db, scope, editor, item)["revision"] == 1
        assert publish(db, scope, editor, item)["idempotent_replay"]
        denied(ValueError, lambda: publish(db, scope, editor, item.model_copy(update={"value":"otro"})))
        denied(ValueError, lambda: publish(db, scope, editor, item.model_copy(update={"request_id":uuid4()})))
        assert graph(db, scope)["edges"][0]["value"] == "lunes"
    for company, product in [("a", "q"), ("b", "p")]:
        with session(company, product) as (db, other):
            assert graph(db, other)["edges"] == []
            assert db.execute("SELECT * FROM knowledge_revision").fetchall() == []
            denied(PermissionError, lambda: graph(db, scope))
            with db.transaction(force_rollback=True):
                denied(InsufficientPrivilege, lambda: db.execute(
                    """INSERT INTO knowledge_revision VALUES
                       (%s,%s,'product','dato',1,'x','test',%s,'alta',%s,repeat('a',64),now())""",
                    (scope.company_id, scope.product_id, editor, uuid4())))
            publish(db, other, editor, item.model_copy(update={"value":"martes"}))
    with session(role="all_app") as (db, s):
        assert graph(db, s)["edges"][0]["value"] == "lunes"
        denied(InsufficientPrivilege, lambda: publish(db, s, editor, Publication(
            **{**item.model_dump(), "request_id":uuid4(), "expected_revision":1})))
    with psycopg.connect("postgresql://all_app@127.0.0.1/postgres") as db:
        assert not db.execute("SELECT * FROM knowledge_root").fetchall()
        assert not db.execute("SELECT * FROM knowledge_revision").fetchall()
        denied(PermissionError, lambda: graph(db, None))
    with session() as (db, s):
        for revision, value in [(1, "jueves"), (2, None)]:
            publish(db, s, editor, Publication(**{**item.model_dump(), "request_id":uuid4(),
                    "expected_revision":revision, "value":value, "reason":"rectificación"}))
        assert graph(db, s)["edges"] == []
        assert len(db.execute("SELECT * FROM knowledge_revision").fetchall()) == 3
    print("GRAPH_ISOLATION_OK")


def run():
    root = Path(__file__).resolve().parents[1]
    name = "all-grafo-" + uuid4().hex[:12]

    def docker(*args, data=None):
        subprocess.run(["docker", *args], input=data, check=True)

    def sql(body):
        docker("exec", "-i", name, "psql", "-Xq", "-v", "ON_ERROR_STOP=1", "-U", "postgres",
               data=body.encode())

    docker("run", "--pull=never", "--rm", "-d", "--network=none", "--name", name,
           "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "postgres:18-alpine")
    try:
        for _ in range(60):
            if not subprocess.call(["docker","exec",name,"pg_isready","-h","127.0.0.1","-U","postgres"],
                                   stdout=subprocess.DEVNULL):
                break
            time.sleep(0.5)
        else:
            raise TimeoutError(name)
        migrations = root / "db/migrations"
        base = (migrations / "20261226000001_core_companies_products.sql").read_text(encoding="utf8")
        up, down = (migrations / "20270101000012_knowledge_graph.sql").read_text(encoding="utf8").split("-- migrate:down")
        sql(base.split("-- migrate:down")[0] + """
            CREATE ROLE all_app LOGIN NOBYPASSRLS;
            CREATE ROLE all_readonly;
            CREATE ROLE editor LOGIN NOBYPASSRLS;
            GRANT SELECT ON company, product_instance TO all_app, editor;
            ALTER DEFAULT PRIVILEGES GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO all_app;
        """ + up + """
            GRANT SELECT ON knowledge_root, knowledge_edge, knowledge_revision TO editor;
            GRANT INSERT ON knowledge_revision TO editor;
            INSERT INTO company(code,name) VALUES ('a','A'),('b','B');
            INSERT INTO product_instance(company_id,code,name) SELECT id,'p','P' FROM company;
            INSERT INTO product_instance(company_id,code,name) SELECT id,'q','Q' FROM company WHERE code='a';
        """)
        import io
        import tarfile
        bundle = io.BytesIO()
        with tarfile.open(fileobj=bundle, mode="w") as tar:
            for module in ("knowledge_graph.py", "database.py", "__init__.py"):
                tar.add(root / "apps/api/app" / module, arcname="app/" + module)
            tar.add(__file__, arcname="test.py")
        docker("run","--pull=never","--rm","-i","--network=container:" + name,
               "--workdir","/tmp/test","--entrypoint","sh","constructordebots-api:latest",
               "-ec","tar xf - && python test.py isolated", data=bundle.getvalue())
        sql(down)
        print("GRAPH_DOWN_OK")
    finally:
        docker("rm", "-f", name)


if __name__ == "__main__":
    isolated_test() if sys.argv[1:] == ["isolated"] else run()
