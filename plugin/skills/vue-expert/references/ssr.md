# Vue SSR Without Nuxt

Server-side rendering with Vue's own APIs (`createSSRApp`, `renderToString`) and a Node server you control. For Nuxt projects (`nuxt.config.ts`, `useFetch`, server routes, route rules, islands, Nuxt 4 upgrades), use the `nuxt-expert` skill instead: Nuxt handles payload transfer, hydration and rendering modes for you.

## When to Use

- An existing Vite + Vue app needs SSR and adopting Nuxt is not an option
- Embedding server-rendered Vue in another Node server (Fastify, Express)
- Understanding or fixing hydration mismatches in any Vue SSR setup

## When Not to Use

- Any Nuxt project: `nuxt-expert`
- Static marketing sites: prerender with Nuxt or VitePress rather than hand-rolled SSR

## Custom SSR with Fastify

For custom Vue 3 SSR without Nuxt, using Fastify as the server and Vite to build both sides. Server and client create the app with the same `createSSRApp` factory and the same state, so the client hydrates the server's markup instead of re-rendering it ([Vue SSR guide](https://vuejs.org/guide/scaling-up/ssr.html), [Vite SSR guide](https://vite.dev/guide/ssr)).

```
├── index.html
├── server.ts
└── src/
    ├── main.ts           # app factory shared by both entries
    ├── entry-client.ts   # browser: hydrate
    └── entry-server.ts   # Node: render to a string
```

```typescript
// src/main.ts
import { createSSRApp } from 'vue'
import App from './App.vue'

export interface InitialState {
  user: { name: string } | null
}

// A fresh app per request on the server; createSSRApp on both sides
export function createApp(initialState: InitialState) {
  const app = createSSRApp(App)
  app.provide('initialState', initialState)
  return { app }
}
```

```typescript
// src/entry-server.ts
import { renderToString } from 'vue/server-renderer'
import { createApp, type InitialState } from './main'

export async function render(initialState: InitialState) {
  // State is provided before rendering, so the HTML reflects it
  const { app } = createApp(initialState)
  return renderToString(app)
}
```

```typescript
// src/entry-client.ts
import { createApp, type InitialState } from './main'

declare global {
  interface Window {
    __INITIAL_STATE__: InitialState
  }
}

// Same factory, same state: mount() hydrates the existing #app markup
const { app } = createApp(window.__INITIAL_STATE__)
app.mount('#app')
```

```html
<!-- index.html -->
<!DOCTYPE html>
<html>
  <head>
    <title>Vue SSR</title>
    <!--app-state-->
  </head>
  <body>
    <div id="app"><!--app-html--></div>
    <script type="module" src="/src/entry-client.ts"></script>
  </body>
</html>
```

```typescript
// server.ts
import fs from 'node:fs/promises'
import path from 'node:path'
import Fastify from 'fastify'
import type { ViteDevServer } from 'vite'

const isProduction = process.env.NODE_ENV === 'production'
const root = import.meta.dirname

const fastify = Fastify({ logger: true })
let vite: ViteDevServer | undefined

if (isProduction) {
  // Hashed client assets from `vite build --outDir dist/client`
  await fastify.register(import('@fastify/static'), {
    root: path.join(root, 'dist/client'),
    index: false,
    wildcard: false // leave the catch-all route below to SSR
  })
} else {
  // Vite serves /src/entry-client.ts and HMR in development
  const { createServer } = await import('vite')
  vite = await createServer({
    server: { middlewareMode: true },
    appType: 'custom'
  })
  await fastify.register(import('@fastify/middie'))
  fastify.use(vite.middlewares)
}

const prodTemplate = isProduction
  ? await fs.readFile(path.join(root, 'dist/client/index.html'), 'utf-8')
  : ''

fastify.get('*', async (request, reply) => {
  const url = request.url
  try {
    let template: string
    let render: (state: unknown) => Promise<string>
    if (vite) {
      template = await vite.transformIndexHtml(
        url,
        await fs.readFile(path.join(root, 'index.html'), 'utf-8')
      )
      render = (await vite.ssrLoadModule('/src/entry-server.ts')).render
    } else {
      template = prodTemplate
      // Server bundle from `vite build --ssr src/entry-server.ts --outDir dist/server`
      // @ts-expect-error build output, absent until the server build runs
      render = (await import('./dist/server/entry-server.js')).render
    }

    // Server-side data fetching, before rendering
    const initialState = await fetchInitialData(url)
    const appHtml = await render(initialState)
    const stateScript = `<script>window.__INITIAL_STATE__ = ${JSON.stringify(initialState).replace(/</g, '\\u003c')}</script>`

    reply
      .type('text/html')
      .send(template.replace('<!--app-state-->', stateScript).replace('<!--app-html-->', appHtml))
  } catch (error) {
    vite?.ssrFixStacktrace(error as Error)
    throw error
  }
})

await fastify.listen({ port: 3000 })
```

```typescript
// vite.config.ts (one config, built twice)
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()]
})
```

```json
{
  "scripts": {
    "dev": "tsx server.ts",
    "build": "npm run build:client && npm run build:server",
    "build:client": "vite build --outDir dist/client",
    "build:server": "vite build --ssr src/entry-server.ts --outDir dist/server",
    "start": "NODE_ENV=production tsx server.ts"
  }
}
```

The client build turns `/src/entry-client.ts` in `index.html` into hashed asset links in `dist/client/index.html`, which the production server uses as its template. The SSR build outputs only `entry-server.js` for Node. Components read the state with `inject('initialState')`; with Pinia, serialize `pinia.state.value` and restore it on the client instead.

Escape `<` in serialized state (or use `devalue`) so a `</script>` inside data cannot break out of the tag.

## Hydration Patterns

### Hydration Mismatch Prevention

```vue
<script setup lang="ts">
import { onMounted, ref, useId } from 'vue'

// Values that differ between server and client render only after mount
const currentTime = ref<string | null>(null)
const windowWidth = ref<number | null>(null)
const inputId = useId() // stable across server and client (Vue 3.5+)

onMounted(() => {
  currentTime.value = new Date().toLocaleTimeString()
  windowWidth.value = window.innerWidth
})
</script>

<template>
  <div>
    <span v-if="currentTime">{{ currentTime }}</span>
    <span v-else>--:--:--</span>
    <span v-if="windowWidth !== null">Width: {{ windowWidth }}px</span>
    <label :for="inputId">Search</label>
    <input :id="inputId" type="search">
  </div>
</template>
```

Common causes: `Date.now()` or `Math.random()` in templates, locale or time zone formatting, `window` checks during setup, and invalid HTML nesting that the browser rewrites before hydration.

### Lazy Hydration (Vue 3.5+)

```ts
import { defineAsyncComponent, hydrateOnIdle, hydrateOnVisible } from 'vue'

// Server-renders normally; hydrates only when scrolled into view
const ReviewsList = defineAsyncComponent({
  loader: () => import('./components/ReviewsList.vue'),
  hydrate: hydrateOnVisible(),
})

// Hydrates when the browser is idle
const Newsletter = defineAsyncComponent({
  loader: () => import('./components/Newsletter.vue'),
  hydrate: hydrateOnIdle(),
})
```

Vue also provides `hydrateOnInteraction` and `hydrateOnMediaQuery`. Keep above-the-fold content on normal hydration. In Nuxt the same strategies are template props (`<LazyReviewsList hydrate-on-visible />`); see `nuxt-expert`.

## Quick Reference

| Pattern | Use Case |
|---------|----------|
| `createSSRApp()` | App instance for SSR and hydration |
| `renderToString()` | Render the app to HTML on the server |
| `useId()` | IDs that match on server and client |
| `onMounted()` | Client-only values without mismatches |
| `defineAsyncComponent({ hydrate })` | Lazy hydration strategies |
| Nuxt projects | Use the `nuxt-expert` skill |
