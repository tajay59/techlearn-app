// Run with: mongosh mongodb://localhost:27017/techlearn create-indexes.js
// Creates all indexes defined in EngSpec §13

const db = db.getSiblingDB('techlearn');

// users
db.users.createIndex({ email: 1 }, { unique: true });
db.users.createIndex({ username: 1 }, { unique: true });
db.users.createIndex({ role: 1 });

// sessions (ADR-0030)
db.sessions.createIndex({ user_id: 1, ended_at: 1 });
db.sessions.createIndex({ expires_at: 1 }, { expireAfterSeconds: 0 });

// tutorials
db.tutorials.createIndex({ slug: 1 }, { unique: true });
db.tutorials.createIndex({ status: 1 });
db.tutorials.createIndex({ author_id: 1 });
db.tutorials.createIndex({ tags: 1 });
db.tutorials.createIndex({ category: 1 });
db.tutorials.createIndex({ track_id: 1 });
db.tutorials.createIndex(
  { title: 'text', subtitle: 'text', description: 'text', tags: 'text', search_text: 'text' },
  {
    weights: { title: 10, tags: 5, subtitle: 3, description: 2, search_text: 1 },
    name: 'full_text_search',
  }
);

// versions
db.versions.createIndex({ tutorial_id: 1, version_number: -1 });
db.versions.createIndex({ tutorial_id: 1, type: 1 });

// assets
db.assets.createIndex({ uploaded_by: 1 });
db.assets.createIndex({ asset_type: 1 });
db.assets.createIndex({ uploaded_at: -1 });
db.assets.createIndex({ transcode_status: 1 });

// progress
db.progress.createIndex({ user_id: 1, tutorial_id: 1 }, { unique: true });
db.progress.createIndex({ tutorial_id: 1 });

// analytics_events
db.analytics_events.createIndex({ tutorial_id: 1, timestamp: -1 });
db.analytics_events.createIndex({ timestamp: 1 }, { expireAfterSeconds: 63072000 });

// notifications: 12 months; email_logs: 90 days (DATA_SCHEMA D-4)
db.notifications.createIndex({ user_id: 1, created_at: -1 });
db.notifications.createIndex({ created_at: 1 }, { expireAfterSeconds: 31536000 });
db.email_logs.createIndex({ to: 1 });
db.email_logs.createIndex({ created_at: 1 }, { expireAfterSeconds: 7776000 });

// mqtt_brokers
db.mqtt_brokers.createIndex({ active: 1 });

print('All indexes created.');
