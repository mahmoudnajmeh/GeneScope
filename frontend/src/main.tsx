import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import * as d3 from "d3";
import {
  AnimatedNumber,
  Helix,
  NavIcon,
  clinicalColors,
  spectrum,
  useSectionReveal,
} from "./visuals";
import { query, type Count, type Overview, type Variant } from "./model";
import "./style.css";
import { Research } from "./Research";

const fmt = new Intl.NumberFormat("en-US");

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
    const atlasColors = [
      "#087e91",
      "#2563c9",
      "#7046ba",
      "#b83276",
      "#a85b0b",
      "#087f61",
      "#2467a8",
      "#8747b1",
    ];
    g.append("rect")
      .attr("width", 17)
      .attr("height", 78)
      .attr("rx", 8.5)
      .attr("fill", "#c5d3e4");
    g.append("rect")
      .attr("y", (d) => 78 - scale(d.count))
      .attr("width", 17)
      .attr("height", (d) => scale(d.count))
      .attr("rx", 8)
      .attr("fill", (_, i) => atlasColors[i % atlasColors.length])
      .attr("class", "atlas-fill");
    g.attr("class", "atlas-chromosome")
      .attr("tabindex", 0)
      .attr("aria-label", (d) => `Chromosome ${d.label}: ${fmt.format(d.count)} records`);
    g.append("text")
      .attr("x", 8.5)
      .attr("y", 96)
      .attr("text-anchor", "middle")
      .attr("fill", "#273e5c")
      .attr("font-size", 12)
      .attr("font-weight", 600)
      .text((d) => d.label);
    g.append("title").text(
      (d) => `Chromosome ${d.label}: ${fmt.format(d.count)} records`,
    );
  }, [data]);
  return (
    <svg
      ref={ref}
      viewBox="0 0 700 112"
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
            sort: false,
            marker: {
              colors: data.map((d) => clinicalColors[String(d.label)] ?? "#91a4be"),
              line: { color: "#ffffff", width: 2 },
            },
          }
        : kind === "line"
          ? {
              type: "scatter",
              mode: "lines+markers",
              x: data.map((d) => d.label),
              y: data.map((d) => d.count),
              line: { color: "#ad91ff", width: 3 },
              marker: { color: "#40d9e8", size: 5 },
              fill: "tozeroy",
              fillcolor: "rgba(173,145,255,0.12)",
            }
          : {
              type: "bar",
              orientation: "h",
              x: data.map((d) => d.count),
              y: data.map((d) => d.label),
              marker: { color: data.map((_, i) => spectrum[i % spectrum.length]) },
            };
    let cancelled = false;
    let cleanup: (() => void) | undefined;
    void import("plotly.js-dist-min")
      .then(({ default: Plotly }) => {
        if (cancelled) {
          return;
        }
        cleanup = () => Plotly.purge(node);
        return Plotly.react(
          node,
          [trace],
          {
            height: window.matchMedia("(min-width: 1150px) and (min-height: 720px)").matches ? 140 : 250,
            margin: { l: kind === "bar" ? 65 : 38, r: 12, t: 5, b: 28 },
            paper_bgcolor: "transparent",
            plot_bgcolor: "transparent",
            font: { color: "#526984", size: 10 },
            showlegend: false,
            xaxis: {
              gridcolor: "#e0e8f2",
              ...(kind === "line" && data.length > 0
                ? {
                    type: "linear",
                    tickmode: "array",
                    tickvals: Array.from(new Set([
                      ...data.map((d) => Number(d.label)).filter((year) => year % 10 === 0),
                      Math.max(...data.map((d) => Number(d.label))),
                    ])).sort((a, b) => a - b),
                    tickangle: -30,
                  }
                : {}),
            },
            yaxis: {
              gridcolor: "#e0e8f2",
              autorange: kind === "bar" ? "reversed" : true,
            },
          },
          { responsive: true, displayModeBar: false },
        );
      })
      .catch(() => {
        if (!cancelled) {
          node.textContent = "Chart unavailable. Reload to retry.";
        }
      });
    return () => {
      cancelled = true;
      cleanup?.();
    };
  }, [data, kind]);
  return <div ref={ref} className={`plot plot-${kind}`} />;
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
  const latestYear = overview?.years.reduce(
    (latest, record) => Math.max(latest, Number(record.label)),
    0,
  );
  const [activeSection, setActiveSection] = useState("overview");
  useEffect(() => {
    const sectionIds = ["overview", "atlas", "explorer", "provenance"];
    const navigation = document.querySelector("aside");
    const root = document.scrollingElement ?? document.documentElement;
    const updateSection = () => {
      const navBottom = Math.max(
        0,
        navigation?.getBoundingClientRect().bottom ?? 0,
      );
      document.documentElement.style.setProperty(
        "--navigation-offset",
        `${Math.ceil(navBottom) + 10}px`,
      );
      const maxScroll = root.scrollHeight - root.clientHeight;
      if (root.scrollTop <= 4) {
        setActiveSection("overview");
        return;
      }
      if (maxScroll > 4 && maxScroll - root.scrollTop <= 4) {
        setActiveSection("provenance");
        return;
      }
      const probe = navBottom + (window.innerHeight - navBottom) * 0.48;
      const current = sectionIds.filter((id) => {
        const element = document.getElementById(id);
        return element && element.getBoundingClientRect().top <= probe;
      }).pop();
      setActiveSection(current ?? "overview");
    };
    const observer = new ResizeObserver(updateSection);
    observer.observe(document.body);
    if (navigation) {
      observer.observe(navigation);
    }
    window.addEventListener("scroll", updateSection, { passive: true });
    window.addEventListener("resize", updateSection);
    updateSection();

    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", updateSection);
      window.removeEventListener("resize", updateSection);
      document.documentElement.style.removeProperty("--navigation-offset");
    };
  }, [overview]);
  useSectionReveal(Boolean(overview));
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
            Genomivelle<small>Human Genomic Analytics</small>
          </strong>
        </a>
        <div className="navlabel">WORKSPACE / 01</div>
        <nav>
          {[
            { id: "overview", label: "Overview", icon: "overview" },
            { id: "atlas", label: "Chromosome atlas", icon: "atlas" },
            { id: "explorer", label: "Variant explorer", icon: "explorer" },
            { id: "provenance", label: "Provenance", icon: "provenance" },
          ].map((item) => (
            <a
              key={item.id}
              href={`#${item.id}`}
              onClick={() => setActiveSection(item.id)}
              aria-current={activeSection === item.id ? "location" : undefined}
            >
              <NavIcon kind={item.icon} />
              <span>{item.label}</span>
            </a>
          ))}
          <a href="/research">
            <NavIcon kind="explorer" />
            <span>Machine learning</span>
          </a>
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
            {error
              ? "Data unavailable"
              : loading
                ? "Loading records"
                : latestYear
                  ? `Latest evaluation in selection: ${latestYear}`
                  : "No dated evaluations in selection"}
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
            <Helix />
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
                  <strong>
                    <AnimatedNumber value={v} />
                  </strong>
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
                Schematic bars use a square-root count scale, not chromosome lengths or genomic
                positions. Mitochondrial records, if present, are excluded from
                this nuclear atlas.
              </p>
            </section>
            <div className="charts">
              <section className="panel clinical-panel">
                <h2>Clinical interpretations</h2>
                <Plot data={overview.categories} kind="donut" />
                <div className="legend">
                  {overview.categories.map((d) => (
                    <div key={d.label}>
                      <i style={{ background: clinicalColors[String(d.label)] ?? "#91a4be" }} />
                      {d.label}
                      <b>{fmt.format(d.count)}</b>
                    </div>
                  ))}
                </div>
              </section>
              <section className="panel gene-panel">
                <h2>Gene coverage</h2>
                <Plot data={overview.genes} kind="bar" />
                <p className="note">
                  Counts reflect the curated dataset, not biological mutation
                  rates.
                </p>
              </section>
              <section className="panel year-panel">
                <h2>Last evaluation year</h2>
                <div className="year-caption">
                  Latest year in selection: <strong>{latestYear || "Not available"}</strong>
                </div>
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
                        <td>
                          <span
                            className="classification"
                            style={{ color: clinicalColors[r.category] ?? "#91a4be" }}
                          >
                            {r.category}
                          </span>
                        </td>
                        <td>{r.conditions.split("|").join(" · ")}</td>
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
          GENOMIVELLE / Human Genomic Analytics{" "}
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
createRoot(document.getElementById("root")!).render(
  window.location.pathname.replace(/\/$/, "") === "/research" ? <Research /> : <App />,
);
