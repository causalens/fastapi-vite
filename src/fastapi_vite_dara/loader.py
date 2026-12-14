# Standard Library
import json
from typing import ClassVar, Dict, Optional
from urllib.parse import urljoin, urlsplit, urlunsplit

# Fastapi Vite
from fastapi_vite_dara.config import settings

# Third Party Libraries - Handle different Jinja versions
try:
    # Third Party Libraries
    from markupsafe import Markup
except ImportError:
    # Third Party Libraries
    from jinja2.utils.markupsafe import Markup


class ViteLoader(object):
    """Vite  manifest loader"""

    instance = None
    manifest: ClassVar[dict]

    def __new__(cls):
        """Singleton manifest loader"""
        if cls.instance is not None:
            return cls.instance
        cls.manifest = {}
        cls.instance = super().__new__(cls)
        cls.instance.parse_manifest()

        return cls.instance

    def parse_manifest(self) -> None:
        """
        Read and parse the Vite manifest file.

        Raises:
            RuntimeError: if cannot load the file or JSON in file is malformed.
        """
        if not settings.hot_reload:
            with open(settings.manifest_path, 'r') as manifest_file:
                manifest_content = manifest_file.read()
            try:
                self.manifest = json.loads(manifest_content)
            except Exception:
                raise RuntimeError(
                    'Cannot read Vite manifest file at {path}'.format(
                        path=settings.manifest_path,
                    )
                )

    def generate_vite_server_url(
        self, path: Optional[str] = None, *, same_origin: bool = False
    ) -> str:
        """Resolve a development asset against the Vite server or the page origin."""
        asset_url = urljoin(settings.static_url, path or '')
        if same_origin:
            # An absolute static URL may already include the public Vite origin.
            # Keep the mount path and avoid a network-path reference starting with //.
            parts = urlsplit(asset_url)
            root_path = f"/{parts.path.lstrip('/')}"
            return urlunsplit(('', '', root_path, parts.query, parts.fragment))

        base_path = '{protocol}://{host}:{port}'.format(
            protocol=settings.server_protocol,
            host=settings.server_host,
            port=settings.server_port,
        )
        return urljoin(base_path, asset_url)

    def generate_script_tag(
        self, src: str, attrs: Optional[Dict[str, str]] = None
    ) -> str:
        """Generates an HTML script tag."""
        attrs_str = ''
        if attrs is not None:
            attrs_str = ' '.join(
                [
                    '{key}="{value}"'.format(key=key, value=value)
                    for key, value in attrs.items()
                ]
            )

        return f'<script {attrs_str} src="{src}"></script>'

    def generate_stylesheet_tag(self, href: str) -> str:
        """
        Generates and HTML <link> stylesheet tag for CSS.

        Arguments:
            href {str} -- CSS file URL.

        Returns:
            str -- CSS link tag.
        """
        return '<link rel="stylesheet" href="{href}" />'.format(href=href)

    def generate_vite_ws_client(self, *, same_origin: bool = False) -> str:
        """
        Generates the script tag for the Vite WS client for HMR.

        Only used in development, in production this method returns
        an empty string.

        Returns:
            str -- The script tag or an empty string.
        """
        if not settings.hot_reload:
            return ''

        return self.generate_script_tag(
            self.generate_vite_server_url('@vite/client', same_origin=same_origin),
            {'type': 'module'},
        )

    def generate_vite_react_hmr(self, *, same_origin: bool = False) -> str:
        """Initialize React Refresh before loading development modules."""
        if settings.is_react and settings.hot_reload:
            base_url = self.generate_vite_server_url(same_origin=same_origin)
            preamble = f"""
                <script type="module">
                import RefreshRuntime from '{base_url}@react-refresh'
                RefreshRuntime.injectIntoGlobalHook(window)
                window.$RefreshReg$ = () => {{}}
                window.$RefreshSig$ = () => (type) => type
                window.__vite_plugin_react_preamble_installed__=true
                </script>
                """
            return preamble
        return ''

    def generate_vite_asset(
        self,
        path: str,
        scripts_attrs: Optional[Dict[str, str]] = None,
        *,
        same_origin: bool = False,
    ) -> str:
        """
        Generates all assets include tags for the file in argument.

        Returns:
            str -- All tags to import this asset in yout HTML page.
        """
        if settings.hot_reload:
            # Keep same-origin modules in document order so React Refresh runs first.
            attrs = {'type': 'module'}
            if not same_origin:
                attrs.update({'async': '', 'defer': ''})
            return self.generate_script_tag(
                self.generate_vite_server_url(path, same_origin=same_origin), attrs
            )

        if path not in self.manifest:
            raise RuntimeError(
                f'Cannot find {path} in Vite manifest at {settings.manifest_path}'
            )

        tags = []
        manifest_entry: dict = self.manifest[path]
        if not scripts_attrs:
            scripts_attrs = {'type': 'module', 'async': '', 'defer': ''}

        # Add dependent CSS
        if 'css' in manifest_entry:
            for css_path in manifest_entry.get('css'):
                tags.append(
                    self.generate_stylesheet_tag(urljoin(settings.static_url, css_path))
                )

        # Add dependent "vendor"
        if 'imports' in manifest_entry:
            for vendor_path in manifest_entry.get('imports'):
                tags.append(
                    self.generate_vite_asset(vendor_path, scripts_attrs=scripts_attrs)
                )

        # Add the script by itself
        tags.append(
            self.generate_script_tag(
                urljoin(settings.static_url, manifest_entry['file']),
                attrs=scripts_attrs,
            )
        )

        return '\n'.join(tags)


def vite_hmr_client(*, same_origin: bool = False) -> Markup:
    """
    Render the Vite client and optional React Refresh preamble during development.

    Set same_origin=True for root-relative URLs when Vite and the page share
    an origin. This option applies only to the current call.
    """
    loader = ViteLoader()
    tags = [
        loader.generate_vite_react_hmr(same_origin=same_origin),
        loader.generate_vite_ws_client(same_origin=same_origin),
    ]
    return Markup('\n'.join(tags))


def vite_asset(
    path: str,
    scripts_attrs: Optional[Dict[str, str]] = None,
    *,
    same_origin: bool = False,
) -> Markup:
    """
    Generates all assets include tags for the file in argument.
    Generates all scripts tags for this file and all its dependencies
    (JS and CSS) by reading the manifest file (for production only).
    In development Vite imports all dependencies by itself.
    Place this tag in <head> section of yout page
    (this function marks automaticaly <script> as "async" and "defer").

    Arguments:
        path {str} -- Path to a Vite asset to include.

    Keyword Arguments:
        scripts_attrs {Optional[Dict[str, str]]} -- Override attributes added to scripts tags. (default: {None})
        same_origin {bool} -- Use root-relative URLs in development only. (default: {False})

    Returns:
        str -- All tags to import this asset in yout HTML page.
    """
    return Markup(
        ViteLoader().generate_vite_asset(
            path, scripts_attrs=scripts_attrs, same_origin=same_origin
        )
    )


def vite_asset_url(path: str) -> str:
    """
    Generates only the URL of an asset managed by ViteJS.
    Warning, this function does not generate URLs for dependant assets.

    Arguments:
        path {str} -- Path to a Vite asset.

    Returns:
        [type] -- The URL of this asset.
    """

    return ViteLoader().generate_vite_asset_url(path)
