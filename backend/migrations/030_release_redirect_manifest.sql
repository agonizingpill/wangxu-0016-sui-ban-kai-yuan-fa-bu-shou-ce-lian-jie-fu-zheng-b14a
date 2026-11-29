CREATE TABLE link_substitutions (
    link_code text PRIMARY KEY REFERENCES retired_links(code),
    section_id bigint NOT NULL REFERENCES guide_sections(id),
    ranking_job bigint NOT NULL REFERENCES jobs(id),
    confirmed_by text NOT NULL REFERENCES users(username),
    rationale text NOT NULL,
    confirmed_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE release_manifests (
    release_code text PRIMARY KEY REFERENCES handbook_releases(code),
    contents jsonb NOT NULL,
    sha256 text NOT NULL,
    signed_by text NOT NULL REFERENCES users(username),
    published_at timestamptz NOT NULL DEFAULT now()
);
