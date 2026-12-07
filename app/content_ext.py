"""Tab 3: extensions as image volumes (PostGIS, TimescaleDB) on pg-main. See content.py for the conventions.

The extension images come from https://github.com/cloudnative-pg/postgres-extensions-containers. They need PostgreSQL 18
(`extension_control_path`) and must be built for the same Debian release as the Postgres image, which is why pg-main runs a
`-standard-trixie` 18 image (config.env owns the tags). Versions and image names reach the text through the @..@ tokens of content.py.
pg-main keeps the extensions for the rest of the demo.
"""
from content import cl, healthy, PSQL_MAIN, DOCS, SETTLE

# After a patch: the operator needs a moment to notice, then the rolling update (replicas first, switchover, old primary last) runs to the end.
WAIT = "sleep 5\n" + SETTLE


# Waits for the two TimescaleDB patches. Both look at the real condition: "every pod is ready" is also true between two pods of a rolling update.
WAIT_IMAGE = ("sleep 5\nuntil [ \"$(kubectl get pods -l cnpg.io/cluster=pg-main,cnpg.io/podRole=instance -o jsonpath='{range .items[*]}{.spec.volumes[*].name}{\"\\n\"}{end}' | grep -c ext-timescaledb-oss)\" "
              "= \"$(kubectl get cluster pg-main -o jsonpath='{.spec.instances}')\" ]; do sleep 2; done      # every pod has the new mount\n" + SETTLE)
WAIT_PRELOAD = ("sleep 5\nuntil kubectl cnpg psql pg-main -- -d app -Atc \"show shared_preload_libraries\" 2>/dev/null | grep -q timescaledb; do sleep 2; done      # the primary restarts last\n" + SETTLE)


def _has_ext(name):
    return lambda s: bool(cl(s, "pg-main") and name in cl(s, "pg-main").get("ext", []) and healthy("pg-main")(s))


def _created(name):
    return lambda s: name in (s.get("dbext") or {}).get("pg-main", [])


def _patch(body):
    """kubectl patch with the change written as YAML: a merge patch, so only these fields move and the rest of pg-main stays as step 2.1 made it."""
    return "kubectl patch cluster pg-main --type merge -p \"$(cat <<'EOF'\n" + body + "\nEOF\n)\""


POSTGIS_BLOCK = """spec:
  postgresql:
    extensions:
    - name: postgis
      image: { reference: "@POSTGIS_IMAGE@" }       # a tiny image that only holds the extension files
      ld_library_path: [system]                     # PostGIS also needs system libraries (GEOS, PROJ), shipped in the same image
      env:
      - { name: GDAL_DATA, value: "${image_root}/share/gdal" }   # ${image_root} is where the image is mounted in the pod
      - { name: PROJ_DATA, value: "${image_root}/share/proj" }"""

# Two patches, in this order. A merge patch replaces a list as a whole, so the first names both extensions: the list is the complete set the cluster has.
# The image volume only reaches a pod when the operator recreates it, and the preload setting is applied to running pods too: set together,
# a Postgres restart in a pod that has no TimescaleDB mount yet fails ("could not access file timescaledb") and the pod crash-loops.
TIMESCALE_IMAGE_BLOCK = """spec:
  postgresql:
    extensions:
    - name: postgis                                 # unchanged
      image: { reference: "@POSTGIS_IMAGE@" }
      ld_library_path: [system]
      env:
      - { name: GDAL_DATA, value: "${image_root}/share/gdal" }
      - { name: PROJ_DATA, value: "${image_root}/share/proj" }
    - name: timescaledb-oss                         # new
      image: { reference: "@TIMESCALEDB_IMAGE@" }"""

TIMESCALE_PRELOAD_BLOCK = """spec:
  postgresql:
    shared_preload_libraries: [timescaledb]         # new: TimescaleDB must be loaded when Postgres starts
    parameters:
      timescaledb.telemetry_level: "off"
      max_locks_per_transaction: "128\""""


def _database(extensions):
    return ("kubectl apply -f - <<'EOF'\napiVersion: postgresql.cnpg.io/v1\nkind: Database\nmetadata: { name: pg-main-app-db }\nspec:\n  cluster: { name: pg-main }\n"
            "  name: app                              # the database that already exists\n  owner: app\n  extensions:\n" + extensions + "\nEOF\n")


def _wait_db(names):
    return ("until [ \"$(kubectl get database pg-main-app-db -o jsonpath='{.status.extensions[?(@.applied==true)].name}')\" = \"" + names + "\" ]; do sleep 1; done\n"
            "kubectl get database pg-main-app-db -o jsonpath='{.status.extensions}{\"\\n\"}'\n\n")


def tabs():
    return [
        # ═══════════════════════════ 3 · EXTENSIONS ═══════════════════════════
        {
            "id": "extensions", "nav": "Extensions", "icon": "build",
            "eyebrow": "Step 3 · Extensions",
            "title": "Extensions: PostGIS and TimescaleDB without building an image",
            "lede": "The classic way to add an extension is to build your own Postgres image. With image volumes the extension is its own small image, "
                    "mounted into the Postgres pod. You add a few lines to the <code>Cluster</code>, and the operator does the rest.",
            "concepts": [
                {"h": "Image volume", "p": "Kubernetes can mount an OCI image, read-only, as a volume. The extension's shared libraries, <code>.control</code> and "
                    "<code>.sql</code> files live in a small image of their own, published by the CloudNativePG project. The Postgres image stays the stock one."},
                {"h": "extension_control_path", "p": "PostgreSQL 18 can look for extensions in more than one directory. The operator mounts each image under "
                    "<code>/extensions/&lt;name&gt;</code> and adds its folders to <code>extension_control_path</code> and <code>dynamic_library_path</code>. "
                    "That is why <code>pg-main</code> runs Postgres 18."},
                {"h": "Declarative CREATE EXTENSION", "p": "The files being there is not the same as the extension being installed in a database. "
                    "A <code>Database</code> resource lists the extensions (and versions) a database must have, and the operator runs <code>CREATE EXTENSION</code> for you."},
            ],
            "docs": [("Image volume extensions", f"{DOCS}/imagevolume_extensions/"),
                     ("Extension images", "https://github.com/cloudnative-pg/postgres-extensions-containers"),
                     ("Declarative databases", f"{DOCS}/declarative_database_management/")],
            "steps": [
                {"id": "3.1", "title": "What can pg-main offer today?", "what": "SELECT from pg_available_extensions: PostGIS and TimescaleDB are not there",
                 "why": "<code>pg-main</code> runs the stock Postgres @PG_FROM_MAJOR@ image. Image volume extensions need PostgreSQL 18 or newer, "
                        "and the extension images are built for Debian trixie, so the catalog entry is a trixie image. "
                        "The query asks Postgres which extensions it could install: PostGIS and TimescaleDB are not on the list.",
                 "cmd": "kubectl get cluster pg-main -o jsonpath='{.status.image}{\"\\n\"}'\n\n" + PSQL_MAIN + " -c \"select count(*) as available_extensions from pg_available_extensions\" \\\n"
                        "  -c \"select name from pg_available_extensions where name in ('postgis', 'timescaledb')\"",
                 "note": "<code>0 rows</code> is the point: the image has no PostGIS. The usual fix is a custom image that someone has to build, scan and keep patched."},
                {"id": "3.2", "title": "Add PostGIS to pg-main", "what": "patch Cluster pg-main: postgresql.extensions with the PostGIS image, rolling update",
                 "done": _has_ext("postgis"),
                 "why": "One block in the <code>Cluster</code>: <code>postgresql.extensions</code>, naming the PostGIS image. PostGIS also needs its system libraries (GEOS, PROJ), "
                        "which come in that same image, so <code>ld_library_path</code> and two <code>env</code> entries point at it. "
                        "Changing the pod's volumes means a <b>rolling update</b>: watch the <b>Live cluster</b> panel. The replicas restart first, then the primary is switched over, "
                        "and each pod gains a <code>+ postgis</code> line.",
                 "cmd": _patch(POSTGIS_BLOCK) + "\n\n" + WAIT + "\n\nkubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole",
                 "note": "If the writer from step 2.5 is running, look at its <code>gap</code> while the primary is switched over. Pulling the extension image is the only download: here it is already on the nodes."},
                {"id": "3.3", "title": "What changed inside the pod?", "what": "kubectl get pod: the image volume and its mount; SHOW the Postgres paths",
                 "why": "Nothing was installed into the Postgres container. The pod has a new volume of type <code>image</code>, mounted read-only at <code>/extensions/postgis</code>, "
                        "and the operator has told Postgres where to look: <code>extension_control_path</code> for the <code>.control</code> files, "
                        "<code>dynamic_library_path</code> for the shared libraries. The last query shows that Postgres now offers the PostGIS extensions.",
                 "cmd": "P=$(kubectl get pods -l cnpg.io/cluster=pg-main,cnpg.io/instanceRole=primary -o name | head -1)\n\n"
                        "kubectl get $P -o jsonpath='{range .spec.volumes[?(@.image)]}volume {.name} = image {.image.reference}{\"\\n\"}{end}'\n\n"
                        "kubectl get $P -o jsonpath='{range .spec.containers[?(@.name==\"postgres\")].volumeMounts[?(@.name==\"ext-postgis\")]}mounted at {.mountPath}{\"\\n\"}{end}'\n\n"
                        + PSQL_MAIN + " -Atc \"show extension_control_path\" -c \"show dynamic_library_path\" \\\n"
                        "  -c \"select name || ' ' || default_version from pg_available_extensions where name like 'postgis%' order by 1\"",
                 "note": "The extension is part of the <b>pod</b>, not of the data: the volumes (PVCs) are untouched. A new instance that joins the cluster gets the same mount."},
                {"id": "3.4", "title": "Create the extension, declaratively", "what": "Database resource: extensions postgis, then a distance query",
                 "done": _created("postgis"),
                 "why": "The files are mounted, but the database <code>app</code> does not have PostGIS yet. A <code>Database</code> resource says which extensions it must have, "
                        "at which version, and the operator runs <code>CREATE EXTENSION</code> on the primary. Then a first spatial query: the distance between Amsterdam and Utrecht, "
                        "measured on the globe (a <code>geography</code>), in kilometres.",
                 "cmd": _database('  - { name: postgis, version: "@POSTGIS_VERSION@" }') + "\n" + _wait_db("postgis")
                        + PSQL_MAIN + " -c '\\dx' \\\n"
                        "  -c \"select postgis_lib_version() as postgis, round(ST_Distance('SRID=4326;POINT(4.9041 52.3676)'::geography, 'SRID=4326;POINT(5.1214 52.0907)'::geography) / 1000) as amsterdam_utrecht_km\"",
                 "note": "<code>\"applied\": true</code> in the status means the operator ran it. To drop an extension again, set <code>ensure: absent</code> on its line."},
                {"id": "3.5", "title": "Add TimescaleDB: a library that must be preloaded", "what": "patch Cluster pg-main twice: the TimescaleDB image first, then shared_preload_libraries",
                 "done": _has_ext("timescaledb-oss"),
                 "why": "TimescaleDB is the same recipe with one difference: it hooks into Postgres at startup, so it must be listed in "
                        "<code>shared_preload_libraries</code>. That takes <b>two patches, in this order</b>. First the image, which makes the operator recreate the pods with the new mount "
                        "(PostGIS is named again: a patch replaces a list as a whole, and the <code>extensions</code> list is the complete set the cluster has). "
                        "Then the preload setting, which only restarts Postgres, replicas first, then the primary. Set together, a restart can hit a pod that has no TimescaleDB mount yet, "
                        "and that pod crash-loops with <code>could not access file \"timescaledb\"</code>. "
                        "The image is the Apache-2 edition of TimescaleDB (<code>timescaledb-oss</code>).",
                 "cmd": _patch(TIMESCALE_IMAGE_BLOCK) + "\n\n" + WAIT_IMAGE + "\n\n" + _patch(TIMESCALE_PRELOAD_BLOCK) + "\n\n" + WAIT_PRELOAD + "\n\nkubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole\n\n"
                        + PSQL_MAIN + " -Atc \"show shared_preload_libraries\"",
                 "note": "To update an extension later, change the tag of its image: the same rolling update, and then the <code>version</code> in the <code>Database</code> resource, "
                         "which makes the operator run <code>ALTER EXTENSION ... UPDATE</code>."},
                {"id": "3.6", "title": "Create TimescaleDB and use it", "what": "Database resource with both extensions, then create_hypertable and time_bucket",
                 "done": _created("timescaledb"),
                 "why": "The <code>Database</code> resource now lists both extensions. Then a time series: a table of sensor readings every ten minutes for a week, "
                        "turned into a <b>hypertable</b> (TimescaleDB splits it into one chunk per day) and summarised per day with <code>time_bucket</code>.",
                 "cmd": _database('  - { name: postgis, version: "@POSTGIS_VERSION@" }\n  - { name: timescaledb, version: "@TIMESCALEDB_VERSION@" }   # new') + "\n" + _wait_db("postgis timescaledb")
                        + PSQL_MAIN + " <<'SQL'\n"
                        "CREATE TABLE IF NOT EXISTS sensor (ts timestamptz NOT NULL, device int, temp double precision);\n"
                        "SELECT create_hypertable('sensor', by_range('ts', interval '1 day'), if_not_exists => true);\n"
                        "TRUNCATE sensor;                                                     -- safe to run this step again\n"
                        "INSERT INTO sensor SELECT t, d, 15 + 5 * random() FROM generate_series(now() - interval '7 days', now(), interval '10 minutes') t, generate_series(1, 3) d;\n"
                        "SELECT time_bucket('1 day', ts) AS day, round(avg(temp)::numeric, 1) AS avg_temp, count(*) AS readings FROM sensor GROUP BY 1 ORDER BY 1;\n"
                        "SELECT hypertable_name, num_chunks FROM timescaledb_information.hypertables;\n"
                        "SQL",
                 "note": "<code>pg-main</code> keeps both extensions for the rest of the demo. The extension config belongs to the <code>Cluster</code>, not to the backup: "
                         "a cluster restored from a backup in the next tabs holds the data but needs its own <code>extensions</code> block to use PostGIS and TimescaleDB. "
                         "TimescaleDB's compression and continuous aggregates are under the Timescale License and not in this image."},
            ],
        },
    ]
