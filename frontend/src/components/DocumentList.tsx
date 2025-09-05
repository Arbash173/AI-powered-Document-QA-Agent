import React, { useState, useEffect } from 'react';
import { FileText, Trash2, Clock, CheckCircle, AlertCircle, X } from 'lucide-react';
import { Document } from '../types';
import { documentService } from '../services/api';

interface DocumentListProps {
  documents: Document[];
  onDocumentsChange: () => void;
}

const DocumentList: React.FC<DocumentListProps> = ({ documents, onDocumentsChange }) => {
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const handleDelete = async (documentId: number) => {
    if (window.confirm('Are you sure you want to delete this document?')) {
      setDeletingId(documentId);
      try {
        await documentService.deleteDocument(documentId);
        onDocumentsChange();
      } catch (error) {
        console.error('Error deleting document:', error);
        alert('Failed to delete document');
      } finally {
        setDeletingId(null);
      }
    }
  };

  const getStatusIcon = (status: Document['processed_status']) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'processing':
        return <Clock className="h-5 w-5 text-yellow-500" />;
      case 'failed':
        return <AlertCircle className="h-5 w-5 text-red-500" />;
      default:
        return <Clock className="h-5 w-5 text-gray-400" />;
    }
  };

  const getStatusText = (status: Document['processed_status']) => {
    switch (status) {
      case 'completed':
        return 'Ready';
      case 'processing':
        return 'Processing';
      case 'failed':
        return 'Failed';
      default:
        return 'Pending';
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (documents.length === 0) {
    return (
      <div className="text-center py-8">
        <FileText className="mx-auto h-12 w-12 text-gray-400 mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">No documents uploaded</h3>
        <p className="text-gray-600">Upload your first document to get started</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-gray-900">Uploaded Documents</h3>
      <div className="grid gap-4">
        {documents.map((document) => (
          <div
            key={document.id}
            className="bg-white border border-gray-200 rounded-lg p-4 shadow-sm hover:shadow-md transition-shadow"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <FileText className="h-8 w-8 text-gray-400" />
                <div className="flex-1">
                  <h4 className="text-sm font-medium text-gray-900 truncate">
                    {document.filename}
                  </h4>
                  <div className="flex items-center space-x-4 text-xs text-gray-500 mt-1">
                    <span>{formatFileSize(document.file_size)}</span>
                    <span>•</span>
                    <span className="uppercase">{document.file_type}</span>
                    {document.total_pages && (
                      <>
                        <span>•</span>
                        <span>{document.total_pages} pages</span>
                      </>
                    )}
                    {document.total_chunks && (
                      <>
                        <span>•</span>
                        <span>{document.total_chunks} chunks</span>
                      </>
                    )}
                  </div>
                  <div className="flex items-center space-x-2 mt-2">
                    {getStatusIcon(document.processed_status)}
                    <span className="text-xs text-gray-600">
                      {getStatusText(document.processed_status)}
                    </span>
                    <span className="text-xs text-gray-400">
                      • {formatDate(document.upload_time)}
                    </span>
                  </div>
                </div>
              </div>
              
              <button
                onClick={() => handleDelete(document.id)}
                disabled={deletingId === document.id}
                className="p-2 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-50"
                title="Delete document"
              >
                {deletingId === document.id ? (
                  <Clock className="h-4 w-4 animate-spin" />
                ) : (
                  <Trash2 className="h-4 w-4" />
                )}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default DocumentList;
