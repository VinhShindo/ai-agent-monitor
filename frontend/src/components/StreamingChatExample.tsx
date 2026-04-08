import { useState } from 'react';
import { StreamingReActDisplay } from './StreamingReActDisplay';
import { ChatStreamService, ReActStreamEvent } from '../services/chatStreamService';
import { Send, Bot } from 'lucide-react';

export const StreamingChatExample = () => {
  const [message, setMessage] = useState('');
  const [events, setEvents] = useState<ReActStreamEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isComplete, setIsComplete] = useState(false);

  const handleSendMessage = async () => {
    if (!message.trim() || isStreaming) return;

    // Reset state
    setEvents([]);
    setIsComplete(false);
    setIsStreaming(true);

    try {
      await ChatStreamService.streamChat(
        message,
        // On event received
        (event) => {
          setEvents(prev => [...prev, event]);
        },
        // On complete
        () => {
          setIsComplete(true);
          setIsStreaming(false);
        },
        // On error
        (error) => {
          console.error('Stream error:', error);
          setEvents(prev => [
            ...prev,
            {
              type: 'error',
              message: error.message || 'Có lỗi xảy ra'
            }
          ]);
          setIsComplete(true);
          setIsStreaming(false);
        },
        // Optional params
        undefined, // sessionId
        undefined, // preferredAgent
        'fast', // modelPreference
      );
    } catch (error) {
      console.error('Failed to start stream:', error);
      setIsStreaming(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold mb-4 text-gray-900 dark:text-white">
          <span className="inline-flex items-center gap-2"><Bot className="h-6 w-6" /> AI Agent với ReAct Process</span>
        </h2>

        {/* Input Area */}
        <div className="flex gap-3 mb-6">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Hỏi về điểm số, lịch học, tư vấn học tập..."
            disabled={isStreaming}
            className="flex-1 px-4 py-3 border border-gray-300 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
          />
          <button
            onClick={handleSendMessage}
            disabled={!message.trim() || isStreaming}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-lg font-medium transition-colors flex items-center gap-2 disabled:cursor-not-allowed"
          >
            <Send className="w-4 h-4" />
            Gửi
          </button>
        </div>

        {/* Streaming Display */}
        {events.length > 0 && (
          <div className="border-t border-gray-200 dark:border-gray-700 pt-6">
            <StreamingReActDisplay
              events={events}
              isComplete={isComplete}
            />
          </div>
        )}

        {/* Example Queries */}
        {events.length === 0 && (
          <div className="mt-6 space-y-2">
            <p className="text-sm font-medium text-gray-700 dark:text-gray-300">
              Thử các câu hỏi mẫu:
            </p>
            <div className="flex flex-wrap gap-2">
              {[
                'Xem điểm của tôi kỳ này',
                'Lịch học tuần này',
                'GPA của tôi bao nhiêu?',
                'Phân tích kết quả học tập'
              ].map((query) => (
                <button
                  key={query}
                  onClick={() => setMessage(query)}
                  className="px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 dark:bg-gray-800 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-full transition-colors"
                >
                  {query}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default StreamingChatExample;
