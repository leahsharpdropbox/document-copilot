"""Align document_chunks search vector and add user-scoped RLS policies.

Revision ID: d2dc1c21c3b4
Revises: 09216b3523c2
Create Date: 2026-07-02 00:00:00.000000
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "d2dc1c21c3b4"
down_revision = "09216b3523c2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE document_chunks
        DROP COLUMN IF EXISTS search_vector_generated;
        """)
    op.execute("""
        ALTER TABLE document_chunks
        DROP COLUMN IF EXISTS search_vector;
        """)
    op.execute("""
        ALTER TABLE document_chunks
        ADD COLUMN search_vector tsvector
        GENERATED ALWAYS AS (to_tsvector('english', coalesce(text, ''))) STORED;
        """)
    op.execute("""
        CREATE INDEX IF NOT EXISTS document_chunks_search_vector_gin
        ON document_chunks
        USING gin (search_vector);
        """)
    op.execute("""
        ALTER TABLE chat_threads ENABLE ROW LEVEL SECURITY;
        ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;
        ALTER TABLE message_citations ENABLE ROW LEVEL SECURITY;

        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'chat_threads' AND policyname = 'chat_threads_owner_policy'
            ) THEN
                CREATE POLICY chat_threads_owner_policy
                ON chat_threads
                FOR ALL
                USING (
                    user_id IN (
                        SELECT id
                        FROM users
                        WHERE email = auth.email()
                    )
                );
            END IF;

            IF NOT EXISTS (
                SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'chat_messages' AND policyname = 'chat_messages_owner_policy'
            ) THEN
                CREATE POLICY chat_messages_owner_policy
                ON chat_messages
                FOR ALL
                USING (
                    thread_id IN (
                        SELECT ct.id
                        FROM chat_threads ct
                        JOIN users u ON u.id = ct.user_id
                        WHERE u.email = auth.email()
                    )
                );
            END IF;

            IF NOT EXISTS (
                SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'message_citations' AND policyname = 'message_citations_owner_policy'
            ) THEN
                CREATE POLICY message_citations_owner_policy
                ON message_citations
                FOR ALL
                USING (
                    message_id IN (
                        SELECT cm.id
                        FROM chat_messages cm
                        JOIN chat_threads ct ON ct.id = cm.thread_id
                        JOIN users u ON u.id = ct.user_id
                        WHERE u.email = auth.email()
                    )
                );
            END IF;
        END
        $$;
        """)


def downgrade() -> None:
    op.execute("""
        DROP POLICY IF EXISTS message_citations_owner_policy ON message_citations;
        DROP POLICY IF EXISTS chat_messages_owner_policy ON chat_messages;
        DROP POLICY IF EXISTS chat_threads_owner_policy ON chat_threads;
        """)
    op.execute("""
        ALTER TABLE document_chunks
        DROP COLUMN IF EXISTS search_vector;
        """)
    op.execute("""
        ALTER TABLE document_chunks
        ADD COLUMN search_vector tsvector;
        """)
