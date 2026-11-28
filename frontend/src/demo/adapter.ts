import fixtures from './fixtures.json'

type Config = {
  method?: string
  url?: string
  params?: Record<string, unknown>
}

const entries = () => Object.entries(fixtures as Record<string, unknown>)

/** Serve the real Workbench UI from fixtures generated out of sample_artifacts. */
export const demoAdapter = (config: Config): Promise<any> => {
  const method = (config.method || 'get').toUpperCase()
  const raw = decodeURIComponent((config.url || '').split('?')[0])
  const key = `GET ${raw}`
  const params = Object.entries(config.params || {}).map(
    ([name, value]) => `${name}=${value}`,
  )
  const columnKey = params.length
    ? `${key}?${params.join('&')}`
    : `GET ${raw}?${(config.url || '').split('?')[1] || ''}`

  const data =
    entries().find(([name]) => name === columnKey)?.[1] ??
    entries().find(([name]) => name === key)?.[1]

  if (data === undefined) {
    const error: any = new Error(`Not available in the demo: ${key}`)
    error.config = config
    error.response = {
      status: 404,
      statusText: 'Not Found',
      data: { detail: 'Not available in the demo' },
      headers: {},
      config,
    }
    return Promise.reject(error)
  }

  return Promise.resolve({
    data,
    status: 200,
    statusText: 'OK',
    headers: {},
    config,
    request: {},
  })
}
