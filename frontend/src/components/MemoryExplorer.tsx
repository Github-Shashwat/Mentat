import { Search } from "lucide-react";

import type { MemoryExplorerProps } from "../types";

export function MemoryExplorer(props: MemoryExplorerProps) {
  const visibleResults = props.results.length > 0 ? props.results.map((result) => result.memory) : props.memories;
  const selected = visibleResults[0] ?? null;

  return (
    <>
      <section className="memory-workspace">
        <div className="memory-panel">
          <h2>Memory Explorer</h2>
          <div className="search-row">
            <input value={props.query} onChange={(event) => props.setQuery(event.target.value)} />
            <button type="button" onClick={props.runSearch}>
              <Search size={16} /> Search
            </button>
          </div>
          <div className="memory-list">
            {visibleResults.slice(0, 12).map((memory) => (
              <article className="memory-item" key={memory.id}>
                <strong>{memory.title}</strong>
                <span>
                  {memory.type} / {memory.source}
                </span>
                <small>{new Date(memory.updated_at).toLocaleString()}</small>
              </article>
            ))}
          </div>
        </div>

        <div className="memory-panel">
          <h2>Document Index</h2>
          <div className="search-row">
            <input value={props.indexPath} onChange={(event) => props.setIndexPath(event.target.value)} />
            <button type="button" onClick={props.runIndexing} disabled={props.indexing}>
              {props.indexing ? "Indexing" : "Index"}
            </button>
          </div>
          <div className="status-grid">
            <div>
              <dt>Indexed</dt>
              <dd>{props.indexStatus?.indexed_files ?? 0}</dd>
            </div>
            <div>
              <dt>Skipped</dt>
              <dd>{props.indexStatus?.skipped_files ?? 0}</dd>
            </div>
            <div>
              <dt>Failed</dt>
              <dd>{props.indexStatus?.failed_files ?? 0}</dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>{props.indexStatus?.running ? "Running" : "Idle"}</dd>
            </div>
          </div>
          {props.error ? <div className="error-banner">{props.error}</div> : null}
        </div>

        <div className="memory-panel memory-inspector">
          <h2>Memory Inspector</h2>
          {selected ? (
            <>
              <strong>{selected.title}</strong>
              <p>{selected.content.slice(0, 1200)}</p>
              <pre>{JSON.stringify(selected.metadata, null, 2)}</pre>
            </>
          ) : (
            <p className="muted">No memories indexed yet.</p>
          )}
        </div>

        <div className="memory-panel">
          <h2>Knowledge Graph Viewer</h2>
          <div className="graph-viewer">
            {props.graph?.nodes.slice(0, 24).map((node) => (
              <div className="graph-node" key={node.id}>
                <strong>{node.label}</strong>
                <small>{node.kind}</small>
              </div>
            ))}
          </div>
          <h3>Relations</h3>
          <div className="edge-list">
            {props.graph?.edges.slice(0, 24).map((edge, index) => (
              <span key={`${edge.source}-${edge.target}-${index}`}>
                {edge.source} {"->"} {edge.target} ({edge.relationship})
              </span>
            ))}
          </div>
        </div>

        <div className="timeline-panel">
          <h2>Memory Timeline</h2>
          {props.memories.slice(0, 10).map((memory) => (
            <article className="timeline-event" key={memory.id}>
              <span>{memory.type}</span>
              <p>{memory.title}</p>
              <small>{new Date(memory.created_at).toLocaleString()}</small>
            </article>
          ))}
        </div>
      </section>
      <footer className="live-console">Background Indexing / Consolidation / Knowledge Cleanup</footer>
    </>
  );
}
