CREATE TABLE users (id text PRIMARY KEY);
CREATE TABLE memberships (
  user_id text REFERENCES users(id), workspace_id text NOT NULL,
  role text NOT NULL CHECK(role IN ('admin','member')), PRIMARY KEY(user_id,workspace_id)
);
CREATE TABLE tasks (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  workspace_id text NOT NULL, title text NOT NULL,
  assignee_id text REFERENCES users(id), created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO users VALUES ('alice'),('bob'),('eve'),('carol'),('mallory');
INSERT INTO memberships VALUES ('alice','w1','admin'),('bob','w1','member'),('eve','w2','admin'),('carol','w2','member');
INSERT INTO tasks(workspace_id,title) VALUES ('w1','团队一任务'),('w2','团队二任务');
