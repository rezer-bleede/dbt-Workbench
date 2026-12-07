import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import useBaseUrl from '@docusaurus/useBaseUrl';
import {FaqJsonLd, HomeJsonLd} from '@site/src/components/seo/JsonLd';
import GitHubCta from '@site/src/components/seo/GitHubCta';
import styles from './index.module.css';
import {sampleProject} from '@site/src/data/sampleProject';

const artifactLabels = [
  {label: 'Manifest', present: sampleProject.artifacts.manifest},
  {label: 'Catalog', present: sampleProject.artifacts.catalog},
  {label: 'Run Results', present: sampleProject.artifacts.run_results},
  {label: 'Docs', present: sampleProject.artifacts.docs},
];

const kpis = [
  { title: 'Sample models', value: sampleProject.models, subtitle: `${sampleProject.project} · bundled sample project`, tag: 'Sample', color: 'success' as const, footer: 'manifest.json' },
  { title: 'Lineage links', value: sampleProject.modelEdges, subtitle: 'model-level dependencies', tag: 'Indexed', color: 'neutral' as const, footer: 'manifest.json' },
  { title: 'Artifacts', value: `${artifactLabels.filter((a) => a.present).length}/4`, subtitle: 'manifest · catalog · run results · docs', tag: sampleProject.artifacts.docs ? 'Complete' : 'Partial', color: 'warning' as const, footer: 'sample_artifacts' },
  { title: 'Run results', value: `${sampleProject.runs.succeeded}/${sampleProject.runs.total}`, subtitle: 'successful results in the sample', tag: sampleProject.runs.failed ? 'Watch' : 'Passed', color: 'success' as const, footer: 'run_results.json' },
];

const features = [
  {
    title: 'Lineage and column lineage clarity',
    description: 'Navigate model-level and column-level lineage graphs with deterministic layouts, impact highlighting, and grouping controls.',
    link: '/docs/lineage-overview/',
    linkLabel: 'Explore dbt lineage visualization',
  },
  {
    title: 'Run orchestration with streaming logs',
    description: 'Launch dbt commands, follow live logs, and review artifacts with a full run history timeline.',
    link: '/docs/run-orchestration/',
    linkLabel: 'See dbt run orchestration',
  },
  {
    title: 'Catalog and docs previews',
    description: 'Browse a searchable data catalog, validate freshness and tests, and serve dbt docs assets from artifacts.',
    link: '/docs/catalog/',
    linkLabel: 'Open the dbt catalog viewer',
  },
];

const homeFaqItems = [
  { question: 'What is dbt-Workbench?', answer: 'dbt-Workbench is an open source dbt UI for lineage visualization, run orchestration, catalog browsing, docs previews, and SQL workspace workflows.' },
  { question: 'Is dbt-Workbench a free dbt Cloud alternative?', answer: 'Yes. dbt-Workbench is MIT-licensed and self-hosted, with no per-seat or per-run pricing, and is designed for local, on-prem, and air-gapped deployments.' },
  { question: 'Does it work with dbt Core?', answer: 'Yes. dbt-Workbench runs dbt Core commands against your project and profiles, reads the generated artifacts, and keeps execution history in its own database.' },
  { question: 'Can I schedule dbt runs with cron?', answer: 'Yes. dbt-Workbench includes a scheduler with timezone-aware cron support and run history diagnostics.' },
  { question: 'Does dbt-Workbench support lineage and column lineage?', answer: 'Yes. You can explore deterministic model-level lineage and optional column-level lineage from dbt artifacts.' },
  { question: 'Can AI agents drive dbt-Workbench?', answer: 'Yes. API keys, a REST API, an MCP server, and an autonomy policy let agents run models, query SQL, inspect lineage, and manage schedules without a human in the loop.' },
];

const pillColor = (c: string) =>
  c === 'success' ? 'pi-pill-success' : c === 'danger' ? 'pi-pill-danger' : c === 'warning' ? 'pi-pill-warning' : 'pi-pill-neutral';

export default function Home(): JSX.Element {
  const appUrl = useBaseUrl('/app/');
  const lineageScreenshotUrl = useBaseUrl('/img/screenshots/lineage-ui.png');
  const demoGifUrl = useBaseUrl('/img/demo.gif');
  const lineageGifUrl = useBaseUrl('/img/lineage-usecase.gif');
  const runGifUrl = useBaseUrl('/img/run-usecase.gif');
  const catalogGifUrl = useBaseUrl('/img/catalog-usecase.gif');
  const sqlGifUrl = useBaseUrl('/img/sql-usecase.gif');
  return (
    <Layout title="dbt-Workbench: Self-Hosted dbt UI for Lineage, Runs, and Docs" description="Self-hosted, open source dbt UI: lineage, runs, catalog, docs, SQL workspace, scheduling and RBAC. A free dbt Cloud alternative you can run air-gapped.">
      <HomeJsonLd />
      <FaqJsonLd items={homeFaqItems} />

      <section className={styles.heroBanner}>
        <div style={{ maxWidth: 1280, margin: '0 auto', padding: '0 2rem' }}>
          <p style={{ margin: '0 0 10px', fontSize: 11, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase', color: '#93c5fd' }}>
            Open source · Self-hosted · MIT
          </p>
          <h1 className={styles.heroTitle}>The self-hosted dbt UI and control plane</h1>
          <p className={styles.heroSubtitle}>
            dbt-Workbench gives analytics and platform teams lineage, run orchestration, catalog and docs, scheduling, a SQL workspace, RBAC, and agent automation in one Docker-deployable UI you control.
          </p>
          <div className={styles.heroActions}>
            <Link className="button button--primary" to={appUrl}>Open the live demo</Link>
            <Link className="button button--secondary" to="/docs/quickstart-docker/">Docker quickstart</Link>
            <Link className="button button--secondary" href="https://github.com/rezer-bleede/dbt-Workbench">GitHub</Link>
          </div>
          <div className={styles.heroLinks}>
            <Link to="/docs/dbt-ui/">dbt UI</Link>
            <Link to="/docs/lineage-overview/">Lineage</Link>
            <Link to="/docs/comparisons/dbt-cloud-vs-dbt-workbench/">vs dbt Cloud</Link>
            <Link to="/docs/air-gapped-on-prem/">Air-gapped</Link>
          </div>
        </div>
      </section>

      <main style={{ padding: '1.5rem 2rem', maxWidth: 1280, margin: '0 auto' }}>
        {/* Header row like Dashboard */}
        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginBottom: 24 }}>
          <div>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--color-text-primary)', margin: 0, letterSpacing: '-0.01em' }}>
              Project Pulse
            </h2>
            <p style={{ fontSize: 12, color: 'var(--color-text-tertiary)', marginTop: 4 }}>
              bundled sample project · dbt command center
            </p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span className="pi-pill pi-pill-success">Sample data</span>
            <Link className="button button--primary" to={useBaseUrl('/app/')} style={{ borderRadius: 10, padding: '8px 14px', fontWeight: 600, fontSize: 13 }}>
              Open the live demo
            </Link>
            <Link to="/docs/quickstart-docker/" style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-brand-primary)' }}>
              Install with Docker
            </Link>
          </div>
        </div>

        {/* KPI row */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16, marginBottom: 24 }}>
          {kpis.map((k) => (
            <div key={k.title} className="pi-card" style={{ position: 'relative' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <p className="pi-kpi-title">{k.title}</p>
                <span className={clsx('pi-pill', pillColor(k.color))}>{k.tag}</span>
              </div>
              <div style={{ marginTop: 10, fontSize: '1.75rem', fontWeight: 700, color: 'var(--color-text-primary)', letterSpacing: '-0.01em' }}>{k.value}</div>
              <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', marginTop: 6 }}>{k.subtitle}</p>
              <div style={{ marginTop: 10, paddingTop: 8, borderTop: '1px solid color-mix(in srgb, var(--color-border-primary) 60%, transparent)', fontSize: 10, color: 'var(--color-text-tertiary)', fontWeight: 600 }}>
                {k.footer}
              </div>
            </div>
          ))}
        </div>

        {/* Main grid */}
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 24, marginBottom: 24 }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
            {/* Sample run results */}
            <div className="pi-card" style={{ padding: '1.25rem 1.5rem' }}>
              <p style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-text-primary)', margin: 0 }}>Sample run results</p>
              <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', margin: '2px 0 14px' }}>Read from sample_artifacts/run_results.json, not live telemetry</p>
              <div style={{ height: 12, borderRadius: 6, overflow: 'hidden', background: 'var(--color-bg-tertiary)' }}>
                <div style={{ width: `${sampleProject.runs.total ? (sampleProject.runs.succeeded / sampleProject.runs.total) * 100 : 0}%`, height: '100%', background: 'var(--chart-3)' }} />
              </div>
              <p style={{ fontSize: 11, color: 'var(--color-text-secondary)', margin: '10px 0 0' }}>
                {sampleProject.runs.succeeded} succeeded · {sampleProject.runs.failed} failed · {sampleProject.runs.total} results
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
            {/* Project overview */}
            <div className="pi-card" style={{ padding: '1.25rem 1.5rem' }}>
              <p style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 12px' }}>Project Overview</p>
              <dl style={{ margin: 0, display: 'flex', flexDirection: 'column', gap: 8, fontSize: 13 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}><dt style={{ color: 'var(--color-text-tertiary)', fontSize: 12 }}>Project</dt><dd style={{ margin: 0, fontWeight: 700, color: 'var(--color-text-primary)' }}>{sampleProject.project}</dd></div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}><dt style={{ color: 'var(--color-text-tertiary)', fontSize: 12 }}>Models</dt><dd style={{ margin: 0, fontWeight: 700, color: 'var(--color-text-primary)' }}>{sampleProject.models}</dd></div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}><dt style={{ color: 'var(--color-text-tertiary)', fontSize: 12 }}>Lineage links</dt><dd style={{ margin: 0, fontWeight: 700, color: 'var(--color-text-primary)' }}>{sampleProject.modelEdges}</dd></div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}><dt style={{ color: 'var(--color-text-tertiary)', fontSize: 12 }}>Columns</dt><dd style={{ margin: 0, fontWeight: 700, color: 'var(--color-text-primary)' }}>{sampleProject.columns}</dd></div>
              </dl>
              <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--color-border-primary)' }}>
                <p style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-tertiary)', margin: '0 0 8px' }}>Artifacts Status</p>
                {artifactLabels.map((a) => (
                  <div key={a.label} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 6 }}>
                    <span style={{ color: 'var(--color-text-secondary)', fontSize: 12 }}>{a.label}</span>
                    <span style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: a.present ? 'var(--color-brand-success)' : 'var(--color-brand-danger)' }}>
                      {a.present ? 'Present' : 'Missing'}
                    </span>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--color-border-primary)' }}>
                <p style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-tertiary)', margin: '0 0 4px' }}>Connected Remote</p>
                <p style={{ fontSize: 11, fontFamily: 'monospace', color: 'var(--color-text-secondary)', margin: 0, wordBreak: 'break-all' }}>https://github.com/rezer-bleede/dbt-Workbench</p>
              </div>
            </div>
          </div>
        </div>

        {/* Product in action */}
        <section style={{ marginBottom: 32, display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 24, alignItems: 'center' }}>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 8px' }}>See the product in action</h2>
            <p style={{ fontSize: 13, color: 'var(--color-text-tertiary)', margin: '0 0 12px', lineHeight: 1.6 }}>
              Explore interactive lineage DAGs, run orchestration with live logs, searchable data catalog, and SQL workspace execution in one place.
            </p>
            <Link to="/docs/screenshots/" style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-brand-primary)' }}>View dbt-Workbench screenshots & GIFs →</Link>
          </div>
          <img
            className={styles.screenshot}
            src={demoGifUrl}
            alt="dbt-Workbench 4-quadrant preview showing 4 key use cases"
            loading="lazy"
          />
        </section>

        {/* dbt Cloud alternative */}
        <section className="pi-card" style={{ padding: '1.25rem 1.5rem', marginBottom: 32, display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 16 }}>
          <div>
            <h2 style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 6px' }}>Looking for a dbt Cloud alternative?</h2>
            <p style={{ margin: 0, fontSize: 13, color: 'var(--color-text-tertiary)' }}>
              Self-hosted, MIT-licensed, and air-gap friendly - with lineage, runs, scheduling, catalog, and RBAC.
            </p>
          </div>
          <Link className="button button--primary" to="/docs/comparisons/dbt-cloud-vs-dbt-workbench/">Compare dbt Cloud vs dbt-Workbench →</Link>
        </section>

        {/* Documentation index re-skinned */}
        <section style={{ marginBottom: 32 }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 16px' }}>Documentation index</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 24 }}>
            <div>
              <h3 style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-tertiary)', margin: '0 0 8px' }}>Core product</h3>
              <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 6 }}>
                <li><Link to="/docs/dbt-ui/">dbt UI overview and workflows</Link></li>
                <li><Link to="/docs/lineage-overview/">dbt lineage visualization</Link></li>
                <li><Link to="/docs/run-orchestration/">dbt run orchestration</Link></li>
                <li><Link to="/docs/sql-workspace/">dbt SQL workspace</Link></li>
                <li><Link to="/docs/ai-overview/">AI copilot and agent automation</Link></li>
              </ul>
            </div>
            <div>
              <h3 style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-tertiary)', margin: '0 0 8px' }}>Operations</h3>
              <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 6 }}>
                <li><Link to="/docs/scheduler/">dbt scheduler and cron runs</Link></li>
                <li><Link to="/docs/air-gapped-on-prem/">air-gapped dbt UI operations</Link></li>
                <li><Link to="/docs/auth-rbac/">dbt RBAC and authentication</Link></li>
              </ul>
            </div>
            <div>
              <h3 style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-tertiary)', margin: '0 0 8px' }}>Data discovery</h3>
              <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 6 }}>
                <li><Link to="/docs/catalog/">dbt catalog viewer</Link></li>
                <li><Link to="/docs/docs-viewer/">dbt docs viewer</Link></li>
                <li><Link to="/docs/artifacts/">dbt artifacts viewer</Link></li>
                <li><Link to="/docs/comparisons/dbt-cloud-vs-dbt-workbench/">dbt platform comparisons</Link></li>
                <li><Link to="/docs/use-cases/self-hosted-dbt-for-regulated-teams/">dbt use-case playbooks</Link></li>
                <li><Link to="/docs/tutorials/setup-dbt-ui-in-under-30-minutes/">dbt implementation tutorials</Link></li>
              </ul>
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section style={{ marginBottom: 32 }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 16px' }}>Frequently asked questions</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 12 }}>
            {homeFaqItems.map((item) => (
              <article key={item.question} className="pi-card">
                <h3 style={{ fontSize: '1.02rem', fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 6px' }}>{item.question}</h3>
                <p style={{ margin: 0, fontSize: 13, color: 'var(--color-text-secondary)', lineHeight: 1.5 }}>{item.answer}</p>
              </article>
            ))}
          </div>
          <div style={{ marginTop: 16 }}>
            <GitHubCta position="bottom" campaign="homepage_footer_cta" label="Explore source code and issues on GitHub" />
          </div>
        </section>

        {/* Interactive demo CTA */}
        <section className="pi-card" style={{ padding: '1.25rem 1.5rem', marginBottom: 32 }}>
          <h2 style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-text-primary)', margin: '0 0 8px' }}>Try the live demo</h2>
          <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', margin: '0 0 12px' }}>The real Workbench UI, read-only, backed by the bundled sample dbt project. No install or sign-up.</p>
          <Link to={useBaseUrl('/app/')} className="button button--primary">Open the live demo →</Link>
        </section>

        <style>{`
          .markdown a { color: var(--color-brand-primary); font-weight: 500; }
          .markdown a:hover { text-decoration: underline; }
          ul li { color: var(--color-text-secondary); font-size: 13px; }
          @media (max-width: 860px) { main > div[style*="2fr 1fr"] { grid-template-columns: 1fr !important; } }
        `}</style>
      </main>
    </Layout>
  );
}
