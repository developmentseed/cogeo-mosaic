"""tests cogeo_mosaic.scripts.cli."""

import json
import os

from click.testing import CliRunner

from cogeo_mosaic.mosaic import MosaicJSON
from cogeo_mosaic.scripts.cli import cogeo_cli

asset1 = os.path.join(os.path.dirname(__file__), "fixtures", "cog1.tif")
asset2 = os.path.join(os.path.dirname(__file__), "fixtures", "cog2.tif")
assets = [asset1, asset2]
mosaic_content = MosaicJSON.from_urls(assets)


def test_create_valid(tmp_path):
    """Should work as expected."""
    runner = CliRunner()
    list_file = str(tmp_path / "list.txt")
    mosaic_file = str(tmp_path / "mosaic.json")
    with open(list_file, "w") as f:
        f.write("\n")
        f.write("\n".join(assets))
        f.write("\n")

    result = runner.invoke(cogeo_cli, ["create", list_file, "--quiet"])
    assert not result.exception
    assert result.exit_code == 0
    assert mosaic_content == MosaicJSON(**json.loads(result.output))

    result = runner.invoke(cogeo_cli, ["create", list_file, "-o", mosaic_file])
    assert not result.exception
    assert result.exit_code == 0
    with open(mosaic_file, "r") as f:
        assert mosaic_content == MosaicJSON.model_validate_json(f.read())

    result = runner.invoke(
        cogeo_cli,
        [
            "create",
            list_file,
            "-o",
            mosaic_file,
            "--tms",
            "WorldMercatorWGS84Quad",
            "--name",
            "my_mosaic",
            "--description",
            "A mosaic",
            "--attribution",
            "someone",
        ],
    )
    assert not result.exception
    assert result.exit_code == 0
    with open(mosaic_file, "r") as f:
        mosaic = MosaicJSON.model_validate_json(f.read())
    assert mosaic.name == "my_mosaic"
    assert mosaic.description == "A mosaic"
    assert mosaic.attribution == "someone"


def test_update_valid(tmp_path):
    """Should work as expected."""
    runner = CliRunner()
    list_file = str(tmp_path / "list.txt")
    mosaic_1 = str(tmp_path / "mosaic_1.json")
    mosaic_2 = str(tmp_path / "mosaic_2.json")
    with open(mosaic_1, "w") as f:
        f.write(MosaicJSON.from_urls([asset1]).model_dump_json(exclude_none=True))

    with open(list_file, "w") as f:
        f.write("\n".join([asset2]))

    result = runner.invoke(cogeo_cli, ["update", list_file, mosaic_1, "--quiet"])
    assert not result.exception
    assert result.exit_code == 0
    with open(mosaic_1, "r") as f:
        updated_mosaic = json.load(f)
        assert updated_mosaic["version"] == "1.0.1"
        assert not mosaic_content.tiles == updated_mosaic["tiles"]

    with open(mosaic_2, "w") as f:
        f.write(MosaicJSON.from_urls([asset1]).model_dump_json(exclude_none=True))

    result = runner.invoke(
        cogeo_cli, ["update", list_file, mosaic_2, "--add-last", "--quiet"]
    )
    assert not result.exception
    assert result.exit_code == 0
    with open(mosaic_2, "r") as f:
        updated_mosaic = json.load(f)
        assert updated_mosaic["version"] == "1.0.1"
        assert mosaic_content.tiles == updated_mosaic["tiles"]


def test_footprint_valid(tmp_path):
    """Should work as expected."""
    runner = CliRunner()
    list_file = str(tmp_path / "list.txt")
    geojson_file = str(tmp_path / "mosaic.geojson")
    with open(list_file, "w") as f:
        f.write("\n".join([asset1, asset2]))

    result = runner.invoke(cogeo_cli, ["footprint", list_file, "--quiet"])
    assert not result.exception
    assert result.exit_code == 0
    footprint = json.loads(result.output)
    assert len(footprint["features"]) == 2

    result = runner.invoke(cogeo_cli, ["footprint", list_file, "-o", geojson_file])
    assert not result.exception
    assert result.exit_code == 0
    with open(geojson_file, "r") as f:
        footprint = json.load(f)
        assert len(footprint["features"]) == 2


def test_from_features(tmp_path):
    """Should work as expected."""
    runner = CliRunner()
    list_file = str(tmp_path / "list.txt")
    geojson_file = str(tmp_path / "mosaic.geojson")
    mosaic_file = str(tmp_path / "mosaic.json")
    with open(list_file, "w") as f:
        f.write("\n".join([asset1, asset2]))

    result = runner.invoke(cogeo_cli, ["footprint", list_file, "-o", geojson_file])
    with open(geojson_file, "r") as f:
        features = f.read()

    result = runner.invoke(
        cogeo_cli,
        [
            "create-from-features",
            "--minzoom",
            "7",
            "--maxzoom",
            "9",
            "--property",
            "path",
            "--quiet",
        ],
        input=features,
    )
    assert not result.exception
    assert result.exit_code == 0
    assert mosaic_content == MosaicJSON(**json.loads(result.output))

    result = runner.invoke(
        cogeo_cli,
        [
            "create-from-features",
            "--minzoom",
            "7",
            "--maxzoom",
            "9",
            "--property",
            "path",
            "-o",
            mosaic_file,
            "--quiet",
        ],
        input=features,
    )
    assert not result.exception
    assert result.exit_code == 0
    with open(mosaic_file, "r") as f:
        assert mosaic_content == MosaicJSON.model_validate_json(f.read())

    result = runner.invoke(
        cogeo_cli,
        [
            "create-from-features",
            "--minzoom",
            "7",
            "--maxzoom",
            "9",
            "--property",
            "path",
            "--name",
            "my_mosaic",
            "--description",
            "A mosaic",
            "--attribution",
            "someone",
            "--quiet",
        ],
        input=features,
    )
    assert not result.exception
    assert result.exit_code == 0
    mosaic = MosaicJSON(**json.loads(result.output))
    assert mosaic.name == "my_mosaic"
    assert mosaic.description == "A mosaic"
    assert mosaic.attribution == "someone"


def test_info_valid():
    """Should work as expected."""
    runner = CliRunner()
    mosaic = os.path.join(os.path.dirname(__file__), "fixtures", "mosaic.json")
    result = runner.invoke(cogeo_cli, ["info", mosaic, "--json"])
    assert not result.exception
    assert result.exit_code == 0
    info = json.loads(result.output)
    assert info["Backend"] == "File"
    assert not info["Compressed"]

    mosaic = os.path.join(os.path.dirname(__file__), "fixtures", "mosaic.json.gz")
    result = runner.invoke(cogeo_cli, ["info", mosaic, "--json"])
    assert not result.exception
    assert result.exit_code == 0
    info = json.loads(result.output)
    assert info["Backend"] == "File"
    assert info["Compressed"]

    mosaic = os.path.join(os.path.dirname(__file__), "fixtures", "mosaic.json.gz")
    result = runner.invoke(cogeo_cli, ["info", mosaic])
    assert not result.exception
    assert result.exit_code == 0
    assert "Compressed: True" in result.output


def test_to_geojson():
    """Should work as expected."""
    runner = CliRunner()
    mosaic = os.path.join(os.path.dirname(__file__), "fixtures", "mosaic.json")
    result = runner.invoke(cogeo_cli, ["to-geojson", mosaic])
    assert not result.exception
    assert result.exit_code == 0
    info = result.output.split("\n")
    assert len(info) == 10
    assert json.loads(info[0])["properties"]["nb_assets"] == 1

    mosaic = os.path.join(os.path.dirname(__file__), "fixtures", "mosaic.json")
    result = runner.invoke(cogeo_cli, ["to-geojson", mosaic, "--features"])
    assert not result.exception
    assert result.exit_code == 0
    info = result.output.split("\n")
    assert len(info) == 10
    assert json.loads(info[0])["properties"]["nb_assets"] == 1

    mosaic = os.path.join(os.path.dirname(__file__), "fixtures", "mosaic.json")
    result = runner.invoke(cogeo_cli, ["to-geojson", mosaic, "--collect"])
    assert not result.exception
    assert result.exit_code == 0
    info = json.loads(result.output)
    assert len(info["features"]) == 9
