"""Optional point query builders. No authentication, HTTP, exports or paid jobs."""

from datetime import date

from .read_context import BOX, LAYERS, POINT


def earth_engine(ee, source, first, stop):
    """Return a lazy ee.Dictionary for one source and one to three complete years."""
    if source not in LAYERS or not 2017 <= first < stop <= 2026 or stop - first > 3:
        raise ValueError("Choose ntl or era within the example interval")
    if source == "era" and stop != first + 1:
        raise ValueError("Use one ERA5 year at a time")
    collection, bands = LAYERS[source]
    pt = ee.Geometry.Point(list(POINT))
    images = ee.ImageCollection(collection)
    if source == "era":
        ids = [f"{first}{m:02}{day:02}T06" for m in range(1, 13) for day in range(1, 6)]
        images = images.filter(ee.Filter.inList("system:index", ids))
        transform = [0.25, 0, -180.125, 0, -0.25, 90.125]
    else:
        images = (images.filterBounds(pt).filterDate(f"{first}-01-01", f"{stop}-01-01")
                  .filter(ee.Filter.calendarRange(1, 5, "day_of_month")))
        transform = [0.00416666666, 0, -180, 0, -0.00416666666, 80]
    images = images.select(bands).sort("system:time_start")
    return ee.Dictionary({
        "collection": collection,
        "projection": images.first().select([0]).projection(),
        "rows": images.getRegion(pt, crs="EPSG:4326", crsTransform=transform),
    })


def sentinel_hub(month):
    """Return a 1 x 1 CDSE Process request for the first five UTC days of a month."""
    first = date.fromisoformat(month + "-01")
    if first.strftime("%Y-%m") != month or not "2018-05" <= month <= "2025-12":
        raise ValueError("Use YYYY-MM within the SLSTR sample")
    return {
        "input": {
            "bounds": {"bbox": list(BOX), "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}},
            "data": [{
                "type": "sentinel-3-slstr-l2",
                "processing": {"upsampling": "NEAREST"},
                "dataFilter": {"timeRange": {
                    "from": month + "-01T00:00:00Z",
                    "to": month + "-05T23:59:59.999Z",
                }},
            }],
        },
        "output": {"width": 1, "height": 1,
                   "responses": [{"identifier": "userdata", "format": {"type": "application/json"}}]},
        "evalscript": """//VERSION=3
function setup() {
  return {
    input: [{bands: ["LST", "LST_uncertainty", "CONFIDENCE", "dataMask"]}],
    mosaicking: "TILE", output: {bands: 1, sampleType: "FLOAT32"}
  };
}
function preProcessScenes(c) {
  c.scenes.tiles = c.scenes.tiles.filter(t => t.sentinel3ProductId.includes("_NT_"));
  return c;
}
var pixels = [];
function evaluatePixel(samples, scenes) {
  pixels.push(samples.map((s, i) => [scenes.tiles[i].sentinel3ProductId,
      s.LST, s.LST_uncertainty, s.CONFIDENCE, s.dataMask]));
  return [0];
}
function updateOutputMetadata(scenes, inputMetadata, outputMetadata) {
  outputMetadata.userData = {pixels: pixels};
}
""",
    }
