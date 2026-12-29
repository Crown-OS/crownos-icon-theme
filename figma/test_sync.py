import unittest

import sync


def tile(name, x, *, fills=None):
    return {
        "name": name,
        "children": [{
            "id": f"frame-{x}",
            "type": "FRAME",
            "absoluteBoundingBox": {"x": x, "y": 0, "width": 128, "height": 128},
            "children": [{
                "id": f"path-{x}",
                "type": "VECTOR",
                "absoluteRenderBounds": {"x": x + 4, "y": 4, "width": 120, "height": 120},
                "fills": fills or [],
            }],
        }],
    }


def plan(cells, manifest, forced=()):
    config = {"grids": [{"node": "grid", "dest": "fixture"}]}
    return sync.plan_icons(config, {"grid": {"children": cells}}, manifest, forced)


class IconSyncTest(unittest.TestCase):
    def test_retry_keeps_successes_when_a_grid_moves(self):
        empty = {"version": None, "icons": {}, "rejected": {}}
        cells = [tile("mail", 0), tile("calendar", 160)]
        first = sync.updated_manifest({"id": "1"}, plan(cells, empty), empty)
        icons = plan(cells, first, {"calendar"})
        icons[1].status = "export-failed"
        partial = sync.updated_manifest({"id": "2"}, icons, first)
        self.assertEqual(partial["version"], {"id": "1"})
        self.assertEqual(partial["incomplete"]["failed"], ["fixture/calendar.svg"])

        retry = plan([tile("mail", 320), tile("calendar", 480)], partial)
        self.assertEqual([icon.status for icon in retry], ["unchanged", "changed"])
        finished = sync.updated_manifest({"id": "2"}, retry, partial)
        self.assertEqual(finished["version"], {"id": "2"})
        self.assertNotIn("incomplete", finished)

    def test_forced_export_still_skips_duplicate_names_and_raster_fills(self):
        cells = [tile("mail", 0), tile("mail", 160), tile("map", 320, fills=[{"type": "IMAGE"}])]
        icons = plan(cells, {"icons": {}, "rejected": {}}, {"mail", "map"})
        self.assertEqual([icon.status for icon in icons], ["duplicate", "raster"])
