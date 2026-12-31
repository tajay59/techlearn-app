import { request, type APIRequestContext } from '@playwright/test'
import { BASE_URL, clientAddress } from './env.ts'
import type { UploadFile } from './files.ts'

/** An access token lasts 15 minutes; one that signs in again does so well before. */
const RENEW_AFTER = 10 * 60_000

/** TechLearn's API as one person, for what a test needs but doesn't test. */
export class Api {
  readonly http: APIRequestContext
  private token: string
  private since = Date.now()
  private readonly signInAgain?: () => Promise<string>

  private constructor(http: APIRequestContext, token: string, signInAgain?: () => Promise<string>) {
    this.http = http
    this.token = token
    this.signInAgain = signInAgain
  }

  /** `signInAgain` is for someone who works longer than one test. */
  static async as(token = '', signInAgain?: () => Promise<string>): Promise<Api> {
    const http = await request.newContext({
      baseURL: BASE_URL,
      ignoreHTTPSErrors: true,
      extraHTTPHeaders: { 'X-Forwarded-For': clientAddress() },
    })
    return new Api(http, token, signInAgain)
  }

  /** The answer's JSON; anything but a success is an error that says why. */
  call = <T = any>(method: string, path: string, data?: unknown) =>
    this.send<T>(path, { method, data })

  private async send<T>(path: string, what: Parameters<APIRequestContext['fetch']>[1]): Promise<T> {
    if (this.signInAgain && Date.now() - this.since > RENEW_AFTER) {
      this.token = await this.signInAgain()
      this.since = Date.now()
    }
    const headers: Record<string, string> = {}
    if (this.token) headers.Authorization = `Bearer ${this.token}`
    const res = await this.http.fetch(`/api/v1${path}`, { ...what, headers })
    const text = await res.text()
    if (!res.ok()) throw new Error(`${what?.method} ${path}: ${res.status()} ${text.slice(0, 300)}`)
    return (text ? JSON.parse(text) : undefined) as T
  }

  get = <T = any>(path: string) => this.call<T>('GET', path)
  post = <T = any>(path: string, data?: unknown) => this.call<T>('POST', path, data)
  put = <T = any>(path: string, data?: unknown) => this.call<T>('PUT', path, data)
  delete = (path: string) => this.call('DELETE', path)

  /** Put a file in the asset library. A video isn't converted yet. */
  async upload(file: UploadFile): Promise<string> {
    const sent = await this.send<{ asset_id: string }>('/assets', {
      method: 'POST',
      multipart: { file },
    })
    return sent.asset_id
  }

  close = () => this.http.dispose()
}
