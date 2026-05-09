import NextAuth, { NextAuthOptions } from "next-auth"

// Determine WHOOP API base URL based on mode
const WHOOP_API_MODE = process.env.NEXT_PUBLIC_WHOOP_API_MODE || "production"
// Browser-facing URL (used for authorize redirect in the user's browser)
const WHOOP_MOCK_URL = process.env.NEXT_PUBLIC_WHOOP_MOCK_URL || "http://localhost:8001"
// Server-side URL (used for token/userinfo requests from the Next.js server)
// Falls back to the browser URL for local dev (where localhost works for both)
const WHOOP_MOCK_INTERNAL_URL = process.env.WHOOP_MOCK_INTERNAL_URL || WHOOP_MOCK_URL
const WHOOP_PRODUCTION_URL = "https://api.prod.whoop.com"

const WHOOP_BASE_URL = WHOOP_API_MODE === "mock" ? WHOOP_MOCK_INTERNAL_URL : WHOOP_PRODUCTION_URL

// OAuth endpoints based on mode
// Token and userinfo are server-side calls -> use internal URL
const WHOOP_TOKEN_URL = WHOOP_API_MODE === "mock"
  ? `${WHOOP_MOCK_INTERNAL_URL}/oauth/token`
  : `${WHOOP_PRODUCTION_URL}/oauth/oauth2/token`

// Authorize is a browser redirect -> use public URL
const WHOOP_AUTHORIZE_URL = WHOOP_API_MODE === "mock"
  ? `${WHOOP_MOCK_URL}/oauth/authorize`
  : `${WHOOP_PRODUCTION_URL}/oauth/oauth2/auth`

// Userinfo is a server-side call -> use internal URL
const WHOOP_USERINFO_URL = WHOOP_API_MODE === "mock"
  ? `${WHOOP_MOCK_INTERNAL_URL}/v1/user/profile/basic`
  : `${WHOOP_PRODUCTION_URL}/developer/v1/user/profile/basic`

// Log the configuration on startup
console.log('[NextAuth WHOOP Config]', {
  mode: WHOOP_API_MODE,
  baseUrl: WHOOP_BASE_URL,
  tokenUrl: WHOOP_TOKEN_URL,
  authorizeUrl: WHOOP_AUTHORIZE_URL,
  userinfoUrl: WHOOP_USERINFO_URL,
})

// Custom Whoop OAuth provider that supports both real and mock WHOOP API
const WhoopProvider = {
  id: "whoop",
  name: "Whoop",
  type: "oauth" as const,
  clientId: WHOOP_API_MODE === "mock"
    ? "mock_client_id"
    : process.env.WHOOP_CLIENT_ID,
  clientSecret: WHOOP_API_MODE === "mock"
    ? "mock_client_secret"
    : process.env.WHOOP_CLIENT_SECRET,
  authorization: {
    url: WHOOP_AUTHORIZE_URL,
    params: {
      scope: "read:cycles read:recovery read:workout read:sleep read:profile offline",
      redirect_uri: `${process.env.NEXTAUTH_URL || "http://localhost:3000"}/api/auth/callback/whoop`
    }
  },
  token: {
    url: WHOOP_TOKEN_URL,
    async request(context: any) {
      const { provider, params } = context

      // Get the redirect_uri from the provider's callback URL
      const redirectUri = provider.callbackUrl

      const body = new URLSearchParams({
        grant_type: "authorization_code",
        code: params.code,
        client_id: provider.clientId,
        client_secret: provider.clientSecret,
        redirect_uri: redirectUri,
      })

      console.log('[Whoop Token Request]', {
        mode: WHOOP_API_MODE,
        url: WHOOP_TOKEN_URL,
        body: Object.fromEntries(body.entries())
      })

      const response = await fetch(WHOOP_TOKEN_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: body.toString(),
      })

      const text = await response.text()
      console.log('[Whoop Token Response]', {
        status: response.status,
        body: text.substring(0, 200)
      })

      const tokens = JSON.parse(text)

      if (!response.ok) {
        throw new Error(`Token request failed: ${JSON.stringify(tokens)}`)
      }

      return { tokens }
    }
  },
  userinfo: {
    url: WHOOP_USERINFO_URL,
    async request(context: any) {
      const { tokens } = context

      console.log('[Whoop Userinfo Request]', {
        mode: WHOOP_API_MODE,
        url: WHOOP_USERINFO_URL,
        token: tokens.access_token?.substring(0, 20) + '...'
      })

      const response = await fetch(WHOOP_USERINFO_URL, {
        headers: {
          Authorization: `Bearer ${tokens.access_token}`,
        },
      })

      const text = await response.text()
      console.log('[Whoop Userinfo Response]', {
        status: response.status,
        body: text.substring(0, 300)
      })

      if (!response.ok) {
        throw new Error(`Userinfo request failed: ${text}`)
      }

      return JSON.parse(text)
    }
  },
  profile(profile: any) {
    console.log('[Whoop Profile Mapping]', profile)
    return {
      id: profile.user_id?.toString() || String(Date.now()),
      email: profile.email || 'user@whoop.com',
      name: profile.first_name && profile.last_name
        ? `${profile.first_name} ${profile.last_name}`
        : 'Whoop User',
      image: null,
    }
  },
}

export const authOptions: NextAuthOptions = {
  providers: [WhoopProvider as any],
  callbacks: {
    async jwt({ token, account, profile, trigger }) {
      // Handle initial sign-in
      if (account) {
        // Exchange Whoop tokens for our backend JWT
        try {
          const backendUrl = process.env.API_INTERNAL_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/v1"

          console.log('[NextAuth] Exchanging Whoop token for backend JWT')

          // Call our backend to exchange Whoop token for backend JWT
          const response = await fetch(`${backendUrl}/auth/whoop/exchange`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              whoop_access_token: account.access_token,
              whoop_refresh_token: account.refresh_token,
              expires_in: account.expires_at ? Math.floor((account.expires_at * 1000 - Date.now()) / 1000) : 3600,
            }),
          })

          if (!response.ok) {
            const errorText = await response.text()
            console.error('[NextAuth] Token exchange failed:', errorText)
            throw new Error(`Token exchange failed: ${errorText}`)
          }

          const data = await response.json()
          console.log('[NextAuth] Token exchange successful, user:', data.user?.email)

          // Store backend JWT tokens
          token.accessToken = data.access_token
          token.refreshToken = data.refresh_token
          token.expiresAt = data.expires_in ? Math.floor(Date.now() / 1000) + data.expires_in : account.expires_at

          // Store Whoop tokens for reference (if needed later)
          token.whoopAccessToken = account.access_token
          token.whoopRefreshToken = account.refresh_token

          // Store user info from backend
          token.userId = data.user?.id
          token.email = data.user?.email
          token.name = data.user?.username

        } catch (error) {
          console.error('[NextAuth] Failed to exchange tokens:', error)
          // Fallback: use Whoop token directly (backend will validate it)
          token.accessToken = account.access_token
          token.refreshToken = account.refresh_token
          token.expiresAt = account.expires_at
        }
      }

      // Handle token refresh - check if token is expired or about to expire
      if (trigger === 'update' && token.refreshToken) {
        const now = Math.floor(Date.now() / 1000)
        const timeUntilExpiry = (token.expiresAt as number || 0) - now

        console.log('[NextAuth] Token refresh check:', {
          timeUntilExpiry,
          willRefresh: timeUntilExpiry < 120,
        })

        // Refresh if token expires in less than 2 minutes
        if (timeUntilExpiry < 120) {
          try {
            const backendUrl = process.env.API_INTERNAL_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/v1"
            console.log('[NextAuth] Refreshing backend JWT token')

            const response = await fetch(`${backendUrl}/auth/refresh`, {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify({
                refresh_token: token.refreshToken,
              }),
            })

            if (!response.ok) {
              const errorText = await response.text()
              console.error('[NextAuth] Token refresh failed:', errorText)
              throw new Error(`Token refresh failed: ${errorText}`)
            }

            const data = await response.json()
            console.log('[NextAuth] Token refreshed successfully')

            // Update tokens
            token.accessToken = data.access_token
            token.refreshToken = data.refresh_token
            token.expiresAt = data.expires_in ? Math.floor(Date.now() / 1000) + data.expires_in : token.expiresAt

            // Update user info if provided
            if (data.user) {
              token.userId = data.user.id
              token.email = data.user.email
              token.name = data.user.username
            }
          } catch (error) {
            console.error('[NextAuth] Failed to refresh token:', error)
            // Return the token as-is, let it expire naturally
          }
        }
      }

      return token
    },
    async session({ session, token }) {
      session.accessToken = token.accessToken as string
      session.refreshToken = token.refreshToken as string
      session.expiresAt = token.expiresAt as number

      // Add user info to session
      if (token.userId) {
        session.user = session.user || {}
        session.user.id = token.userId as string
        session.user.email = token.email as string
        session.user.name = token.name as string
      }

      return session
    },
  },
  pages: {
    signIn: '/auth/signin',
    error: '/auth/error',
  },
  session: {
    strategy: "jwt",
  },
  debug: process.env.NODE_ENV === 'development',
}

export default NextAuth(authOptions)
