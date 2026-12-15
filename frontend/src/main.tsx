import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import * as d3 from "d3";
import Plotly from "plotly.js-dist-min";
import { query, type Count, type Overview, type Variant } from "./model";
import "./style.css";

const fmt = new Intl.NumberFormat("en-US");
const palette = ["#7ddbc4", "#efad79", "#8baaff", "#d6c3f1", "#a2adb5"];
const categories = [
  "Pathogenic / likely",
  "Benign / likely",
  "Uncertain",
  "Conflicting",
  "Other / not provided",
];

/**
 * Render the 24 nuclear chromosomes as a schematic count atlas,
 * not a physical ideogram.
 */
function Atlas({ data }: { data: Count[] }) {
  const ref = useRef<SVGSVGElement>(null);
  useEffect(() => {
    const svg = d3.select(ref.current);
    svg.selectAll("*").remove();
    const labels = [
      ...Array.from({ length: 22 }, (_, i) => String(i + 1)),
      "X",
      "Y",
    ];
    const values = labels.map((label) => ({
      label,
      count: data.find((d) => String(d.label) === label)?.count ?? 0,
    }));
    const scale = d3
      .scaleSqrt()
      .domain([0, d3.max(values, (d) => d.count) || 1])
      .range([0, 72]);
    const g = svg
      .selectAll("g")
      .data(values)
      .join("g")
      .attr("transform", (_, i) => `translate(${18 + i * 28},12)`);
    g.append("rect")
      .attr("width", 13)
      .attr("height", 78)
      .attr("rx", 6.5)
      .attr("fill", "#23343e");
    g.append("rect")
      .attr("y", (d) => 78 - scale(d.count))
      .attr("width", 13)
      .attr("height", (d) => scale(d.count))
      .attr("rx", 6)
      .attr("fill", "#7ddbc4");
    g.append("text")
      .attr("x", 6.5)
      .attr("y", 96)
      .attr("text-anchor", "middle")
      .attr("fill", "#aabcc5")
      .attr("font-size", 10)
      .text((d) => d.label);
    g.append("title").text(
      (d) => `Chromosome ${d.label}: ${fmt.format(d.count)} records`,
    );
  }, [data]);
  return (
    <svg
      ref={ref}
      viewBox="0 0 700 120"
      role="img"
      aria-label="Record counts by nuclear chromosome"
    />
  );
}

/** Display an interactive Plotly chart with consistent research-oriented styling. */
function Plot({
  data,
  kind,
}: {
  data: Count[];
  kind: "bar" | "line" | "donut";
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const node = ref.current!;
    const trace =
      kind === "donut"
        ? {
            type: "pie",
            hole: 0.72,
            labels: data.map((d) => d.label),
            values: data.map((d) => d.count),
            textinfo: "none",
            marker: { colors: palette },
          }
        : kind === "line"
          ? {
              type: "scatter",
              mode: "lines+markers",
              x: data.map((d) => d.label),
              y: data.map((d) => d.count),
              line: { color: palette[0], width: 2 },
            }
          : {
              type: "bar",
              orientation: "h",
              x: data.map((d) => d.count),
              y: data.map((d) => d.label),
              marker: { color: palette[0] },
            };
    void Plotly.react(
      node,
      [trace],
      {
        height: 250,
        margin: { l: kind === "bar" ? 75 : 45, r: 18, t: 12, b: 42 },
        paper_bgcolor: "transparent",
        plot_bgcolor: "transparent",
        font: { color: "#aabcc5", size: 11 },
        showlegend: false,
        xaxis: { gridcolor: "#263842" },
        yaxis: {
          gridcolor: "#263842",
          autorange: kind === "bar" ? "reversed" : true,
        },
      },
      { responsive: true, displayModeBar: false },
    );
    return () => Plotly.purge(node);
  }, [data, kind]);
  return <div ref={ref} className="plot" />;
}

/** Coordinate filters, scientific summaries, and paginated source records. */
function App() {
  const [gene, setGene] = useState("");
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [overview, setOverview] = useState<Overview>();
  const [rows, setRows] = useState<Variant[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Variant>();
  const q = query(gene, category, search);
  useEffect(() => {
    const c = new AbortController();
    setLoading(true);
    setError("");
    const get = async (url: string) => {
      const r = await fetch(url, { signal: c.signal });
      if (!r.ok) {
        throw Error(`API response ${r.status}`);
      }
      return r.json();
    };
    Promise.all([
      get(`/api/overview?${q}`),
      get(`/api/variants?${q}&offset=${page * 25}`),
    ])
      .then(([o, v]) => {
        setOverview(o);
        setRows(v.items);
        setTotal(v.total);
        setLoading(false);
      })
      .catch((e) => {
        if (e.name !== "AbortError") {
          setError(e.message);
          setLoading(false);
        }
      });
    return () => c.abort();
  }, [q, page]);
  return (
    <div className="shell">
      <aside>
        <a className="brand" href="#overview">
          <span className="mark">
            G<span>+</span>
          </span>
          <strong>
            GeneScope<small>GENOMIC EVIDENCE ATLAS</small>
          </strong>
        </a>
        <div className="navlabel">WORKSPACE / 01</div>
        <nav>
          <a href="#overview">01 &nbsp; Overview</a>
          <a href="#atlas">02 &nbsp; Chromosome atlas</a>
          <a href="#explorer">03 &nbsp; Variant explorer</a>
          <a href="#provenance">04 &nbsp; Provenance</a>
        </nav>
        <div className="asidefoot">
          <i /> NCBI CLINVAR
          <br />
          <span>GRCh38 · Research use</span>
        </div>
      </aside>
      <main>
        <header>
          <span>RESEARCH WORKSPACE / HUMAN GENOMICS</span>
          <span className="status">
            <i />{" "}
            {error
              ? "API unavailable"
              : loading
                ? "Loading snapshot"
                : "Snapshot connected"}
          </span>
        </header>
        <section className="hero" id="overview">
          <div>
            <div className="eyebrow">01 / EVIDENCE LANDSCAPE</div>
            <h1>
              Variation, <em>in focus.</em>
            </h1>
            <p>
              Explore clinical interpretations of human genetic variation across
              a curated panel of genes. Every record traces back to ClinVar.
            </p>
          </div>
          <div className="herofigure" aria-hidden="true">
            <svg viewBox="0 0 270 145">
              {Array.from({ length: 34 }, (_, i) => {
                const x = 8 + i * 7.7,
                  y = Math.sin(i * 0.27) * 47;
                return (
                  <g key={i}>
                    <line
                      x1={x}
                      y1={72 + y}
                      x2={x}
                      y2={72 - y}
                      stroke="#36565c"
                    />
                    <circle cx={x} cy={72 + y} r="2.7" fill="#7ddbc4" />
                    <circle cx={x} cy={72 - y} r="2.7" fill="#8baaff" />
                  </g>
                );
              })}
            </svg>
            <span>ILLUSTRATIVE DNA MOTIF / NOT SEQUENCE DATA</span>
          </div>
        </section>
        <div className="filters">
          <label>
            GENE
            <select
              value={gene}
              onChange={(e) => {
                setGene(e.target.value);
                setPage(0);
              }}
            >
              <option value="">All genes</option>
              {overview?.options.map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>
          <label>
            CLASSIFICATION
            <select
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setPage(0);
              }}
            >
              <option value="">All classifications</option>
              {categories.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          <label>
            SEARCH
            <input
              value={search}
              placeholder="Variant ID, name or condition"
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <button
            onClick={() => {
              setGene("");
              setCategory("");
              setSearch("");
              setPage(0);
            }}
          >
            Reset
          </button>
        </div>
        {error && (
          <p role="alert" className="error">
            {error}. Check API and ingestion logs.
          </p>
        )}
        {loading && <p role="status">Loading scientific records…</p>}
        {overview && (
          <>
            <div className="metrics">
              {Object.entries(overview.stats).map(([k, v], i) => (
                <article key={k}>
                  <span>
                    0{i + 1} / {k.toUpperCase()}
                  </span>
                  <strong>{fmt.format(v)}</strong>
                  <small>
                    {
                      [
                        "Variant–gene records",
                        "Distinct variation IDs",
                        "Selected gene symbols",
                        "Uncertain records",
                      ][i]
                    }
                  </small>
                </article>
              ))}
            </div>
            <section className="panel" id="atlas">
              <div className="sectionhead">
                <div>
                  <span className="eyebrow">02 / GENOMIC DISTRIBUTION</span>
                  <h2>Chromosome atlas</h2>
                </div>
                <span>GRCh38 · Record counts</span>
              </div>
              <Atlas data={overview.chromosomes} />
              <p className="note">
                Schematic bars show counts, not chromosome lengths or genomic
                positions. Mitochondrial records, if present, are excluded from
                this nuclear atlas.
              </p>
            </section>
            <div className="charts">
              <section className="panel">
                <h2>Clinical interpretations</h2>
                <Plot data={overview.categories} kind="donut" />
                <div className="legend">
                  {overview.categories.map((d, i) => (
                    <div key={d.label}>
                      <i style={{ background: palette[i % palette.length] }} />
                      {d.label}
                      <b>{fmt.format(d.count)}</b>
                    </div>
                  ))}
                </div>
              </section>
              <section className="panel">
                <h2>Gene coverage</h2>
                <Plot data={overview.genes} kind="bar" />
                <p className="note">
                  Counts reflect the curated dataset, not biological mutation
                  rates.
                </p>
              </section>
              <section className="panel">
                <h2>Last evaluation year</h2>
                <Plot data={overview.years} kind="line" />
                <p className="note">
                  Records with known evaluation dates only. Not incidence or
                  submission growth.
                </p>
              </section>
            </div>
            <section className="panel" id="explorer">
              <div className="sectionhead">
                <div>
                  <span className="eyebrow">03 / SOURCE RECORDS</span>
                  <h2>Variant explorer</h2>
                </div>
                <a className="download" href={`/api/export?${q}`}>
                  Export CSV ↓
                </a>
              </div>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Variant ID",
                        "Gene",
                        "Chromosome",
                        "Classification",
                        "Condition",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={`${r.variation_id}-${r.gene}`}>
                        <td>
                          <button
                            className="link"
                            onClick={() => setSelected(r)}
                          >
                            {r.variation_id}
                          </button>
                        </td>
                        <td>{r.gene}</td>
                        <td>{r.chromosome}</td>
                        <td>{r.category}</td>
                        <td>{r.conditions}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="pagination">
                <span>
                  {total ? page * 25 + 1 : 0}–{Math.min((page + 1) * 25, total)}{" "}
                  of {fmt.format(total)}
                </span>
                <button
                  disabled={page === 0}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  disabled={(page + 1) * 25 >= total}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </section>
            <section className="panel" id="provenance">
              <span className="eyebrow">04 / TRANSPARENCY</span>
              <h2>Scientific provenance</h2>
              <p>
                Source:{" "}
                <a href={overview.snapshot.source}>
                  NCBI ClinVar variant summary
                </a>{" "}
                · Imported{" "}
                {new Date(overview.snapshot.retrieved_at).toLocaleString()}
              </p>
              <p className="hash">SHA-256: {overview.snapshot.sha256}</p>
              <p>
                Exact gene symbols, GRCh38, one row per variation ID and gene.
                Clinical interpretations are submitted assertions and may change
                or conflict. This tool is not for diagnosis, treatment or
                individual risk prediction.
              </p>
            </section>
          </>
        )}
        <footer>
          GENESCOPE / OPEN SCIENTIFIC ANALYTICS{" "}
          <span>NCBI ClinVar · Research only</span>
        </footer>
      </main>
      {selected && (
        <div className="overlay" onClick={() => setSelected(undefined)}>
          <section
            role="dialog"
            aria-modal="true"
            aria-label="Variant details"
            onClick={(e) => e.stopPropagation()}
          >
            <button onClick={() => setSelected(undefined)}>Close ×</button>
            <h2>
              {selected.gene} / {selected.variation_id}
            </h2>
            <p>{selected.name}</p>
            <p>{selected.significance}</p>
            <p>{selected.conditions}</p>
            <p>{selected.review}</p>
            <p>
              Position: {selected.chromosome}:{selected.position ?? "Unknown"}
            </p>
            <a
              target="_blank"
              rel="noreferrer"
              href={`https://www.ncbi.nlm.nih.gov/clinvar/variation/${encodeURIComponent(selected.variation_id)}/`}
            >
              Open original ClinVar record ↗
            </a>
          </section>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
