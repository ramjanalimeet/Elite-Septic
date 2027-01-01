"""Which composed hero image (scripts/images/make_hero_images.py) each page shows."""
BY_SERVICE = {
    'septic-tank-installation': 'installation', 'septic-tank-repair': 'repair', 'septic-tank-inspection': 'inspection',
    'septic-system-replacement': 'replacement', 'emergency-septic-service': 'emergency', 'septic-system-maintenance': 'maintenance',
    'drain-cleaning': 'drain', 'sewer-line-repair': 'sewer', 'sewer-camera-inspection': 'camera',
}
BY_PATH = {
    '/lufkin-tx/': 'lufkin', '/jasper-tx/': 'jasper', '/service-areas/polk-county-tx/': 'polk', '/service-areas/rusk-county-tx/': 'rusk',
    '/service-areas/houston-county-tx/': 'houston', '/service-areas/trinity-county-tx/': 'trinity', '/service-areas/sabine-county-tx/': 'sabine',
    '/service-areas/': 'areas', '/services/': 'services', '/contact/': 'contact', '/about/': 'about', '/blog/': 'blog',
    '/thank-you/': 'contact', '/404/': 'inspection',
}


def hero_art(path: str) -> str | None:
    name = BY_PATH.get(path) or BY_SERVICE.get(path.strip('/').split('/')[-1])
    return f'/assets/hero/{name}-d-1.webp' if name else None
