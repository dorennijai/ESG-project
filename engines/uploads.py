class UploadedDocument:
    """File-like document used by the extractors and tests."""

    def __init__(self, name, data):
        if not name:
            raise ValueError("Document name is required.")
        if not isinstance(data, (bytes, bytearray)):
            raise ValueError("Document data must be bytes.")
        self.name = str(name)
        self._data = bytes(data)

    def getvalue(self):
        return self._data
