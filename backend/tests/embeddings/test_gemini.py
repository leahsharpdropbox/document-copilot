from unittest.mock import MagicMock, patch

from app.embeddings.gemini import embed_documents


def test_embed_documents_batches_and_returns_vectors():
    mock_embedding = MagicMock(values=[0.1, 0.2, 0.3])
    mock_response = MagicMock(embeddings=[mock_embedding, mock_embedding])
    mock_client = MagicMock()
    mock_client.models.embed_content.return_value = mock_response

    with patch("app.embeddings.gemini._client", return_value=mock_client):
        with patch("app.embeddings.gemini.settings") as mock_settings:
            mock_settings.gemini_embedding_model = "gemini-embedding-001"
            mock_settings.gemini_embedding_dimensions = 1536
            result = embed_documents(["alpha", "beta"])

    assert result == [[0.1, 0.2, 0.3], [0.1, 0.2, 0.3]]
    mock_client.models.embed_content.assert_called_once()
    call_kwargs = mock_client.models.embed_content.call_args.kwargs
    assert call_kwargs["contents"] == ["alpha", "beta"]
    assert call_kwargs["config"].task_type == "RETRIEVAL_DOCUMENT"
    assert call_kwargs["config"].output_dimensionality == 1536
