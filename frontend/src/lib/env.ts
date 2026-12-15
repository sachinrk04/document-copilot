export type Env = {
  apiBaseUrl: string
  supabaseUrl: string
  supabaseAnonKey: string
}

function required(name: string, value: string | undefined): string {
  const trimmed = value?.trim()
  if (!trimmed) {
    throw new Error(`Missing required env var: ${name}`)
  }
  return trimmed
}

function requiredUrl(name: string, value: string | undefined): string {
  const raw = required(name, value)
  try {
    new URL(raw)
  } catch {
    throw new Error(`${name} must be a valid URL`)
  }
  return raw.replace(/\/$/, "")
}

export const env: Env = {
  apiBaseUrl: requiredUrl("VITE_API_BASE_URL", import.meta.env.VITE_API_BASE_URL),
  supabaseUrl: requiredUrl("VITE_SUPABASE_URL", import.meta.env.VITE_SUPABASE_URL),
  supabaseAnonKey: required(
    "VITE_SUPABASE_ANON_KEY",
    import.meta.env.VITE_SUPABASE_ANON_KEY,
  ),
}
