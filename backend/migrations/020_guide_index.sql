CREATE TABLE guide_documents (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    branch text NOT NULL REFERENCES handbook_branches(code),
    locale text NOT NULL CHECK (locale IN ('zh-CN','en')),
    path text NOT NULL,
    source_revision text NOT NULL,
    markdown text NOT NULL,
    document_sha256 text NOT NULL,
    UNIQUE(branch,locale,path,source_revision)
);
CREATE INDEX guide_head ON guide_documents(branch,locale,path,id DESC);

CREATE TABLE guide_sections (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id bigint NOT NULL REFERENCES guide_documents(id),
    fragment text NOT NULL,
    heading text NOT NULL,
    passage text NOT NULL,
    line_number integer NOT NULL CHECK (line_number >= 1),
    passage_sha256 text NOT NULL,
    UNIQUE(document_id,fragment)
);

CREATE TABLE anchor_attestations (
    section_id bigint PRIMARY KEY REFERENCES guide_sections(id),
    export_ref text NOT NULL,
    confirmed_line integer NOT NULL CHECK (confirmed_line >= 1),
    checked_by text NOT NULL REFERENCES users(username),
    checked_at timestamptz NOT NULL DEFAULT now()
);
