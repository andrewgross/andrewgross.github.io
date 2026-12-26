AUTHOR = 'Andrew Gross'
SITENAME = 'gross.systems'
# SITEURL = "https://gross.systems"

import pathlib

PLUGIN_PATHS = [str(pathlib.Path(__file__).resolve().parent / 'plugins')]
PLUGINS = ['git_history']

PATH = "content"

TIMEZONE = 'America/New_York'

DEFAULT_LANG = 'En'

# Feed generation is usually not desired when developing
FEED_ALL_ATOM = 'feeds/all.atom.xml'
CATEGORY_FEED_ATOM = None
TRANSLATION_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None

STATIC_PATHS = ['images', 'extra']
EXTRA_PATH_METADATA = {
    'extra/CNAME': {'path': 'CNAME'},
    'extra/favicon.svg': {'path': 'favicon.svg'},
    'extra/og.svg': {'path': 'og.svg'},
    'extra/og.png': {'path': 'og.png'},
}

DISPLAY_PAGES_ON_MENU = False
DISPLAY_CATEGORIES_ON_MENU = False
OUTPUT_PATH = 'docs/'
THEME = './themes/custom'

# Blogroll
LINKS = (
)

# Social widget
SOCIAL = (
    ("bluesky", "@gross.systems"),
)

DEFAULT_PAGINATION = False

# Uncomment following line if you want document-relative URLs when developing
# RELATIVE_URLS = True
