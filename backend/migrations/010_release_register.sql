CREATE TABLE handbook_branches (
    code text PRIMARY KEY,
    product text NOT NULL,
    maintainer text NOT NULL REFERENCES users(username)
);

CREATE TABLE handbook_releases (
    code text PRIMARY KEY,
    branch text NOT NULL REFERENCES handbook_branches(code),
    version text NOT NULL,
    created_by text NOT NULL REFERENCES users(username),
    UNIQUE (branch,version)
);

CREATE TABLE retired_links (
    code text PRIMARY KEY,
    release_code text NOT NULL REFERENCES handbook_releases(code),
    locale text NOT NULL CHECK (locale IN ('zh-CN','en')),
    old_path text NOT NULL,
    old_fragment text NOT NULL,
    context text NOT NULL,
    recorded_by text NOT NULL REFERENCES users(username),
    UNIQUE (release_code,locale,old_path,old_fragment)
);
