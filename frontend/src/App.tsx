import React, { useState, useEffect } from 'react';
import { Upload, MessageSquare, FileText, Settings, Menu, X } from 'lucide-react';
import DocumentUpload from './components/DocumentUpload';
import DocumentList from './components/DocumentList';
import ChatInterface from './components/ChatInterface';
import { Document } from './types';
import { documentService, healthService } from './services/api';

type Tab = 'upload' | 'documents' | 'chat';

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<Tab>('upload');
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [sessionId] = useState(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [healthStatus, setHealthStatus] = useState<any>(null);

  useEffect(() => {
    loadDocuments();
    checkHealth();
  }, []);

  const loadDocuments = async () => {
    try {
      const docs = await documentService.getDocuments();
      setDocuments(docs);
    } catch (error) {
      console.error('Error loading documents:', error);
    } finally {
      setLoading(false);
    }
  };

  const checkHealth = async () => {
    try {
      const status = await healthService.checkHealth();
      setHealthStatus(status);
    } catch (error) {
      console.error('Error checking health:', error);
    }
  };

  const handleUploadSuccess = () => {
    loadDocuments();
  };

  const handleDocumentsChange = () => {
    loadDocuments();
  };

  const getTabIcon = (tab: Tab) => {
    switch (tab) {
      case 'upload':
        return <Upload className="h-5 w-5" />;
      case 'documents':
        return <FileText className="h-5 w-5" />;
      case 'chat':
        return <MessageSquare className="h-5 w-5" />;
    }
  };

  const getTabLabel = (tab: Tab) => {
    switch (tab) {
      case 'upload':
        return 'Upload Documents';
      case 'documents':
        return 'Document Manager';
      case 'chat':
        return 'Q&A Chat';
    }
  };

  const renderTabContent = () => {
    switch (activeTab) {
      case 'upload':
        return <DocumentUpload onUploadSuccess={handleUploadSuccess} />;
      case 'documents':
        return <DocumentList documents={documents} onDocumentsChange={handleDocumentsChange} />;
      case 'chat':
        return <ChatInterface sessionId={sessionId} documents={documents} />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <h1 className="text-xl font-semibold text-gray-900">
                Document Q&A System
              </h1>
              {healthStatus && (
                <div className="ml-4 flex items-center">
                  <div className={`w-2 h-2 rounded-full mr-2 ${
                    healthStatus.status === 'healthy' ? 'bg-green-500' : 'bg-red-500'
                  }`} />
                  <span className="text-sm text-gray-600">
                    {healthStatus.status === 'healthy' ? 'Connected' : 'Disconnected'}
                  </span>
                </div>
              )}
            </div>
            
            {/* Mobile menu button */}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="md:hidden p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100"
            >
              {sidebarOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
          </div>
        </div>
      </header>

      <div className="flex">
        {/* Sidebar */}
        <div className={`
          fixed inset-y-0 left-0 z-50 w-64 bg-white shadow-lg transform transition-transform duration-300 ease-in-out md:relative md:translate-x-0
          ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
        `}>
          <div className="flex flex-col h-full">
            <div className="flex-1 flex flex-col pt-5 pb-4 overflow-y-auto">
              <nav className="mt-5 flex-1 px-2 space-y-1">
                {(['upload', 'documents', 'chat'] as Tab[]).map((tab) => (
                  <button
                    key={tab}
                    onClick={() => {
                      setActiveTab(tab);
                      setSidebarOpen(false);
                    }}
                    className={`group flex items-center px-2 py-2 text-sm font-medium rounded-md w-full transition-colors ${
                      activeTab === tab
                        ? 'bg-primary-100 text-primary-900'
                        : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                    }`}
                  >
                    {getTabIcon(tab)}
                    <span className="ml-3">{getTabLabel(tab)}</span>
                  </button>
                ))}
              </nav>
            </div>
            
            {/* Footer */}
            <div className="flex-shrink-0 flex border-t border-gray-200 p-4">
              <div className="flex items-center">
                <Settings className="h-5 w-5 text-gray-400" />
                <span className="ml-2 text-sm text-gray-600">Powered by LangGraph</span>
              </div>
            </div>
          </div>
        </div>

        {/* Main content */}
        <div className="flex-1 flex flex-col">
          <main className="flex-1">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
              {loading ? (
                <div className="flex items-center justify-center h-64">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
                  <span className="ml-2 text-gray-600">Loading...</span>
                </div>
              ) : (
                renderTabContent()
              )}
            </div>
          </main>
        </div>
      </div>

      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-gray-600 bg-opacity-75 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
    </div>
  );
};

export default App;
