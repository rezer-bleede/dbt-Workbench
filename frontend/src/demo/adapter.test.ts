import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { demoAdapter } from './adapter'

const manifest = JSON.parse(
  readFileSync('../sample_artifacts/manifest.json', 'utf8'),
) as { nodes: Record<string, { resource_type: string; depends_on?: { nodes: string[] } }> }

const modelPrefix = 'model.test_project.'
const models = Object.entries(manifest.nodes).filter(
  ([id, node]) => id.startsWith(modelPrefix) && node.resource_type === 'model',
)

describe('demo fixtures', () => {
  it('serve the real sample manifest through the demo adapter', async () => {
    const graph: any = await demoAdapter({ method: 'get', url: '/lineage/graph' })
    expect(graph.data.nodes.map((node: any) => node.id).sort()).toEqual(
      models.map(([id]) => id).sort(),
    )

    const edges = models.flatMap(([id, node]) =>
      (node.depends_on?.nodes ?? [])
        .filter((parent) => parent.startsWith(modelPrefix))
        .map((parent) => `${parent} -> ${id}`),
    )
    expect(
      graph.data.edges
        .map((edge: any) => `${edge.source} -> ${edge.target}`)
        .sort(),
    ).toEqual(edges.sort())
  })

  it('resolves model and column impact queries', async () => {
    const impact: any = await demoAdapter({
      method: 'get',
      url: `/lineage/upstream/${encodeURIComponent(`${modelPrefix}stg_orders`)}`,
    })
    expect(impact.data.downstream).toContain(`${modelPrefix}customers`)

    const column: any = await demoAdapter({
      method: 'get',
      url: `/lineage/upstream/${modelPrefix}stg_orders`,
      params: { column: 'order_id' },
    })
    expect(column.status).toBe(200)
  })

  it('rejects endpoints that are not available in the demo', async () => {
    await expect(demoAdapter({ method: 'get', url: '/sql/execute' })).rejects.toThrow(
      /Not available in the demo/,
    )
  })
})
