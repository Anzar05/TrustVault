
import os

from storages.backends.s3 import S3Storage


class PrivateSupabaseStorage(S3Storage):
    """Store documents in a private Supabase bucket."""

    def __init__(self, **kwargs):
        super().__init__(
            bucket_name=os.environ["SUPABASE_STORAGE_BUCKET"],
            access_key=os.environ["SUPABASE_S3_ACCESS_KEY_ID"],
            secret_key=os.environ["SUPABASE_S3_SECRET_ACCESS_KEY"],
            endpoint_url=os.environ["SUPABASE_S3_ENDPOINT_URL"],
            region_name=os.environ["SUPABASE_S3_REGION_NAME"],
            default_acl=None,
            file_overwrite=False,
            addressing_style="path",
            signature_version="s3v4",
            **kwargs,
        )

    def url(self, name, parameters=None, expire=None, http_method=None):
        raise NotImplementedError(
            "Private documents must only be accessed through Django."
        )
