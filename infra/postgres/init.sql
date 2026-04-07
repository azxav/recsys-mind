CREATE TABLE IF NOT EXISTS news_catalog (
  news_id TEXT PRIMARY KEY,
  category TEXT,
  subcategory TEXT,
  title TEXT,
  abstract TEXT,
  url TEXT,
  title_entities TEXT,
  abstract_entities TEXT,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS experiments (
  experiment_id TEXT,
  user_id TEXT,
  variant TEXT,
  assigned_at TIMESTAMP DEFAULT now(),
  PRIMARY KEY (experiment_id, user_id)
);

CREATE TABLE IF NOT EXISTS model_registry_meta (
  model_name TEXT,
  model_version TEXT,
  stage TEXT,
  created_at TIMESTAMP DEFAULT now()
);
