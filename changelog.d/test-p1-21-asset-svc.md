### Fixed

- Searching the asset library by name works again; it failed with a server error on MongoDB 9.
- The asset library's total stays the same from page to page, and files of the same size or name are each listed once when sorted by size or name.
- "Where is this file used" and the warning before deleting a file in use name the tutorials. (DATA-3)
- Uploading a video again while the first copy is still being converted, or after that failed, converts it; the new copy used to stay unfinished for good.
- After a retry, the uploader is told whether the video is ready or has failed. (API-21, NTF-6)
- A damaged picture is refused with the reason, where it used to fail as a server error and leave its file behind. A file with a very long extension can be uploaded.
- Browsing the library no longer uses up the 20 uploads a minute.
- A tag of only spaces is refused.

### Changed

- asset-svc's critical files (uploads, the library, serving and deleting files) are tested to 99%, and CI now holds them at 90% or more. (P1-21 step 2)
