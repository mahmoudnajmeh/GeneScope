"""Read-only analytical API for the curated ClinVar snapshot."""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from psycopg.rows import dict_row

from genomivelle.db import connect
from genomivelle.ml_api import router as ml_router

app = FastAPI(
    title="Genomivelle", description="Human Genomic Analytics", version="2.0.0"
)
app.include_router(ml_router)


def filters(gene: str, category: str, search: str):
    """Construct parameterized filters shared by analytics and export."""
    clauses, values = [], []
    for key, value in (("gene", gene), ("category", category)):
        if value:
            clauses.append(f"{key} = %s")
            values.append(value)
    if search:
        clauses.append("(name ILIKE %s OR conditions ILIKE %s OR variation_id = %s)")
        values.extend([f"%{search}%", f"%{search}%", search])
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), values


@app.get("/api/health")
def health():
    """Check availability of the imported data."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM variants LIMIT 1")
        if not cur.fetchone():
            raise HTTPException(503, "Snapshot unavailable")
    return {"status": "ok"}


@app.get("/api/overview")
def overview(gene: str = "", category: str = "", search: str = ""):
    """Aggregate record-level counts without inferring disease prevalence."""
    where, params = filters(gene, category, search)
    with connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT source, retrieved_at, sha256, genes FROM snapshot LIMIT 1")
        snapshot = cur.fetchone()
        cur.execute(
            "SELECT count(*) AS records, "
            "count(DISTINCT variation_id) AS variants, "
            "count(DISTINCT gene) AS genes, "
            "count(*) FILTER (WHERE category='Uncertain') AS uncertain FROM variants"
            + where,
            params,
        )
        stats = cur.fetchone()
        groups = {}
        for name, field in (
            ("categories", "category"),
            ("chromosomes", "chromosome"),
            ("genes", "gene"),
            ("reviews", "review"),
        ):
            cur.execute(
                f"SELECT {field} AS label, count(*) AS count FROM variants"
                + where
                + f" GROUP BY {field} ORDER BY count DESC",
                params,
            )
            groups[name] = cur.fetchall()
        cur.execute(
            "SELECT extract(year FROM evaluated)::int AS label, "
            "count(*) AS count FROM variants"
            + (where + " AND" if where else " WHERE")
            + " evaluated IS NOT NULL GROUP BY 1 ORDER BY 1",
            params,
        )
        groups["years"] = cur.fetchall()
        cur.execute("SELECT DISTINCT gene FROM variants ORDER BY gene")
        options = [r["gene"] for r in cur.fetchall()]
    return {"snapshot": snapshot, "stats": stats, "options": options, **groups}


@app.get("/api/variants")
def variants(
    gene: str = "",
    category: str = "",
    search: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
):
    """Return a stable page of matching variant-gene records."""
    where, params = filters(gene, category, search)
    with connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT count(*) AS total FROM variants" + where, params)
        total = cur.fetchone()["total"]
        cur.execute(
            "SELECT * FROM variants"
            + where
            + " ORDER BY gene, variation_id LIMIT %s OFFSET %s",
            [*params, limit, offset],
        )
        return {"total": total, "items": cur.fetchall()}


@app.get("/api/export")
def export(gene: str = "", category: str = "", search: str = ""):
    """Stream the selected records as CSV using PostgreSQL COPY."""
    where, params = filters(gene, category, search)

    def stream():
        """Keep the connection open for the duration of the download."""
        with connect() as conn, conn.cursor() as cur:
            with cur.copy(
                "COPY (SELECT * FROM variants"
                + where
                + " ORDER BY gene, variation_id) TO STDOUT WITH CSV HEADER",
                params,
            ) as copy:
                for block in copy:
                    yield bytes(block)

    return StreamingResponse(
        stream(),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="genomivelle-variants.csv"'
        },
    )
