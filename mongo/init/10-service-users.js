// One MongoDB user per service, each with readWrite on the TechLearn database,
// and collMod on the collections the service owns, so that it can give them
// their schema (techlearn_common.schemas). Nothing else: no admin rights, no
// other databases. TAD RISK-29.
//
// Runs by itself when MongoDB starts on an empty volume. On a volume that
// already holds data, run it by hand; it is safe to run again, and it resets
// each user's password and roles to the values below:
//
//   docker compose exec mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" \
//     -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
//     /docker-entrypoint-initdb.d/10-service-users.js'
//
// Passwords come from MONGO_PASSWORD_<SERVICE>_SVC in the mongodb container's
// environment (docker-compose.yml). Keep them URL-safe: they go into MONGO_URI.

const dbName = process.env.MONGO_DB_NAME || "techlearn";
// The collections each service owns (docs/DATA_SCHEMA.md section 5.1).
const services = {
  auth: ["sessions"],
  user: ["users"],
  tutorial: [
    "audit_log",
    "notifications",
    "poll_votes",
    "progress",
    "scheduled_jobs",
    "series",
    "series_versions",
    "simulation_sites",
    "tracks",
    "tutorials",
    "versions",
  ],
  asset: ["asset_refs", "assets"],
  settings: ["font_pairings", "platform_settings"],
  search: [],
  mqtt: ["mqtt_brokers"],
  notif: ["email_logs"],
  shop: ["shop_products"],
};
const admin = db.getSiblingDB("admin");

for (const [name, collections] of Object.entries(services)) {
  const user = `${name}_svc`;
  const variable = `MONGO_PASSWORD_${name.toUpperCase()}_SVC`;
  const pwd = process.env[variable];
  if (!pwd) {
    throw new Error(`${variable} is not set`);
  }
  const role = `${user}_schemas`;
  const privileges = collections.map((collection) => ({
    resource: { db: dbName, collection },
    actions: ["collMod"],
  }));
  if (admin.getRole(role)) {
    admin.updateRole(role, { privileges, roles: [] });
  } else {
    admin.createRole({ role, privileges, roles: [] });
  }
  const roles = [
    { role: "readWrite", db: dbName },
    { role, db: "admin" },
  ];
  if (admin.getUser(user)) {
    admin.updateUser(user, { pwd, roles });
    print(`updated ${user}`);
  } else {
    admin.createUser({ user, pwd, roles });
    print(`created ${user}`);
  }
}
