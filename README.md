# fastapi-vite

Integration for FastAPI and Vite JS

## what?

This package is designed to make working with javascript assets easier.

fastapi-vite enables the jinja filters required to render asset URLs to jinja templates

Inspired by `django-vite` @ [https://github.com/MrBin99/django-vite]

## installation

Install using pip

```shell
pip install fastapi-vite-dara
```

## Usage

Configure Jinja templating for FastAPI

```python
import fastapi_vite_dara

templates = Jinja2Templates(directory='templates')
templates.env.globals['vite_hmr_client'] = fastapi_vite_dara.vite_hmr_client
templates.env.globals['vite_asset'] = fastapi_vite_dara.vite_asset

```

### Configure Vite

Here is an example used to test this plugin

```javascript
import { defineConfig } from 'vite'
import reactRefresh from '@vitejs/plugin-react-refresh'
const Dotenv = require("dotenv");
import path from "path";
Dotenv.config({ path: path.join(__dirname, ".env") });

const STATIC_URL = process.env.STATIC_URL;
// https://vitejs.dev/config/
export default defineConfig({
  base: `${STATIC_URL}`,
  clearScreen: false,
  plugins: [
    reactRefresh(),

  ],
  build: {
    target: "esnext",
    outDir: "./static/",
    emptyOutDir: true,
    assetsDir: "",
    manifest: true,
    rollupOptions: {
      input:  "./assets/javascript/main.tsx"
    },
  },

  root: ".", // You can change the root path as you wish

})

```

### Configure Templates

Use both helpers in the page head. During development, they load modules from
the configured Vite server.

```html
{{ vite_hmr_client() }}
{{ vite_asset('assets/javascript/main.tsx') }}
```

If a reverse proxy serves the page and Vite on the same origin, pass
`same_origin=True` to both helpers.

```html
{{ vite_hmr_client(same_origin=True) }}
{{ vite_asset('assets/javascript/main.tsx', same_origin=True) }}
```

For example, a static URL of `https://vite.example.test/static/` then produces
`/static/@vite/client`, `/static/@react-refresh` (when React is enabled), and
`/static/assets/javascript/main.tsx`. Set Vite's `base` to the same path
(`/static/` here). Same-origin entry modules run in document order so React
Refresh initializes first. The option applies only to that render. In production,
`vite_hmr_client()` emits no scripts and `vite_asset()` uses the manifest
and configured static URL as usual.
