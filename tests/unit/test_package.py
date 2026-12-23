from importlib.metadata import distribution

import rag_chunking_lab


def test_installed_package_is_importable() -> None:
    assert distribution("rag-chunking-lab").metadata["Name"] == "rag-chunking-lab"
    assert rag_chunking_lab.__file__ is not None
