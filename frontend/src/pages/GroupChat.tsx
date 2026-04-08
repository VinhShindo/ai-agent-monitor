import React, { useState, useEffect, useRef } from 'react';
import { Send, Smile, Paperclip, Hash, Users, Bell, Search, MoreVertical, Pin, Image, Sparkles, ArrowLeft, Home, Bot, Circle, Laugh, Heart, ThumbsUp, PartyPopper, Flame, HandMetal } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import './GroupChat.css';

interface Group {
  id: number;
  name: string;
  slug: string;
  avatar_url?: string;
  group_type: string;
  unread_count: number;
  last_activity_at: string;
}

interface Message {
  id: number;
  content: string;
  user: {
    id: number;
    full_name: string;
    email: string;
  };
  created_at: string;
  reactions?: Record<string, number[]>;
  is_pinned?: boolean;
  attachments?: any[];
  is_ai?: boolean;  // AI message metadata
  ai_agent?: string;  // Agent type (general, rag, etc.)
}

interface Member {
  id: number;
  user: {
    id: number;
    full_name: string;
    email: string;
  };
  role: string;
  is_online?: boolean;
}

const GroupChat: React.FC = () => {
  const navigate = useNavigate();
  const [groups, setGroups] = useState<Group[]>([]);
  const [selectedGroup, setSelectedGroup] = useState<Group | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [newMessage, setNewMessage] = useState('');
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [ws, setWs] = useState<WebSocket | null>(null);
  const [showEmojiPicker, setShowEmojiPicker] = useState(false);
  const [showMembers, setShowMembers] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';
    const WS_BASE = (import.meta.env.VITE_API_URL || '/api');
  const token = localStorage.getItem('access_token');

  const quickReactions = [
    { label: 'Smile', value: ':smile:', icon: Laugh },
    { label: 'Love', value: ':love:', icon: Heart },
    { label: 'Like', value: ':like:', icon: ThumbsUp },
    { label: 'Celebrate', value: ':celebrate:', icon: PartyPopper },
    { label: 'Hot', value: ':hot:', icon: Flame },
    { label: 'Great', value: ':great:', icon: HandMetal },
  ] as const;

  // Fetch current user
  useEffect(() => {
    if (!token) {
      window.location.href = '/login';
      return;
    }

    fetch(`${API_BASE_URL}/auth/me`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => res.json())
      .then(data => setCurrentUser(data))
      .catch(err => console.error('Failed to fetch user:', err));
  }, [token]);

  // Auto-join appropriate groups on first visit
  useEffect(() => {
    if (!token || !currentUser) return;

    // Call auto-join endpoint
    fetch(`${API_BASE_URL}/social/chat/auto-join`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => {
        if (!res.ok) {
          console.warn('Auto-join response not OK:', res.status);
        }
        return res.json();
      })
      .then(data => {
        console.log('Auto-join result:', data);
        if (data.success) {
          console.log(`Joined ${data.groups?.length || 0} groups`);
        }
        // Fetch groups after auto-join (even if join failed, user might already be member)
        fetchGroups();
      })
      .catch(err => {
        console.error('Auto-join failed:', err);
        // Still try to fetch groups
        fetchGroups();
      });
  }, [currentUser]);

  // Fetch groups
  const fetchGroups = () => {
    if (!token) return;

    fetch(`${API_BASE_URL}/social/chat/groups`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          setGroups(data.groups);
          if (data.groups.length > 0 && !selectedGroup) {
            setSelectedGroup(data.groups[0]);
          }
        }
      })
      .catch(err => console.error('Failed to fetch groups:', err));
  };

  // Fetch messages when group selected
  useEffect(() => {
    if (!selectedGroup || !token) return;

    // Fetch messages
    fetch(`${API_BASE_URL}/social/chat/groups/${selectedGroup.id}/messages?limit=50`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          setMessages(data.messages.reverse());
          scrollToBottom();
        }
      })
      .catch(err => console.error('Failed to fetch messages:', err));

    // Fetch members
    fetchMembers();
  }, [selectedGroup, token]);

  const fetchMembers = () => {
    if (!selectedGroup || !token) return;
    
    fetch(`${API_BASE_URL}/social/chat/groups/${selectedGroup.id}/members`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          setMembers(data.members);
        }
      })
      .catch(err => console.error('Failed to fetch members:', err));
  };

  // WebSocket connection
  useEffect(() => {
    if (!selectedGroup || !token) return;

    // API_BASE_URL already contains the full URL (e.g., http://localhost:11620/api)
    // Convert http:// to ws:// or https:// to wss://
    const apiUrl = API_BASE_URL.replace(/^http/, 'ws');
    const wsUrl = `${apiUrl}/social/chat/ws/${selectedGroup.id}?token=${token}`;
    console.log(`Connecting to WebSocket: ${wsUrl}`);
    const websocket = new WebSocket(wsUrl);

    websocket.onopen = () => {
      console.log('WebSocket connected to group:', selectedGroup.name);
    };

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log('WebSocket message received:', data);
      
      if (data.type === 'new_message') {
        setMessages(prev => [...prev, data.message]);
        scrollToBottom();
      } else if (data.type === 'user_online') {
        console.log(`User ${data.user_id} is now ONLINE`);
        // Refetch members to update online status
        fetchMembers();
      } else if (data.type === 'user_offline') {
        console.log(`User ${data.user_id} is now OFFLINE`);
        // Refetch members to update online status
        fetchMembers();
      } else if (data.type === 'typing') {
        // TODO: Show typing indicator
        console.log(`${data.user_name || data.user_id} is typing...`);
      }
    };

    websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    websocket.onclose = (event) => {
      console.log('WebSocket closed:', event.code, event.reason);
    };

    setWs(websocket);

    return () => {
      console.log('Cleaning up WebSocket connection');
      websocket.close();
    };
  }, [selectedGroup, token]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const sendMessage = async () => {
    if (!newMessage.trim() || !selectedGroup || !token) return;

    const isAICommand = newMessage.trim().startsWith('/ai');

    try {
      const response = await fetch(`${API_BASE_URL}/social/chat/groups/${selectedGroup.id}/messages`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          content: newMessage,
          message_type: 'text'
        })
      });

      if (response.ok) {
        setNewMessage('');
        
        // Show notification for AI command
        if (isAICommand) {
          console.log('AI processing your question...');
          // You could show a toast notification here
        }
      }
    } catch (error) {
      console.error('Failed to send message:', error);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const reactToMessage = async (messageId: number, emoji: string) => {
    if (!token) return;

    try {
      await fetch(`${API_BASE_URL}/social/chat/messages/${messageId}/react`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ emoji })
      });
    } catch (error) {
      console.error('Failed to react:', error);
    }
  };

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  };

  const getGroupInitial = (name: string) => {
    return name.charAt(0).toUpperCase();
  };

  if (!currentUser) {
    return <div className="loading">Loading...</div>;
  }

  return (
    <div className="group-chat-container">
      {/* Sidebar - Groups List */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <h2>DNU Social</h2>
          <button className="icon-button">
            <Search size={18} />
          </button>
        </div>

        <div className="groups-list">
          {groups.map(group => (
            <div
              key={group.id}
              className={`group-item ${selectedGroup?.id === group.id ? 'active' : ''}`}
              onClick={() => setSelectedGroup(group)}
            >
              <div className="group-icon">
                {group.avatar_url ? (
                  <img src={group.avatar_url} alt={group.name} />
                ) : (
                  <span>{getGroupInitial(group.name)}</span>
                )}
              </div>
              <div className="group-info">
                <div className="group-name">{group.name}</div>
                <div className="group-type">{group.group_type}</div>
              </div>
              {group.unread_count > 0 && (
                <div className="unread-badge">{group.unread_count}</div>
              )}
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          <div className="user-profile">
            <div className="avatar">
              {currentUser.full_name?.charAt(0).toUpperCase()}
            </div>
            <div className="user-info">
              <div className="user-name">{currentUser.full_name}</div>
              <div className="user-status"><Circle size={10} fill="currentColor" /> Online</div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="chat-main">
        {selectedGroup ? (
          <>
            {/* Chat Header */}
            <header className="chat-header">
              <div className="chat-header-left">
                <button className="back-button" onClick={() => navigate('/student/dashboard')} title="Về trang chủ">
                  <Home size={20} />
                </button>
                <div className="header-icon-wrapper">
                  <Hash size={24} className="header-icon" />
                </div>
                <div className="header-info">
                  <div className="header-label">DNU SOCIAL CHAT</div>
                  <h3 className="header-title">{selectedGroup.name}</h3>
                  <p className="channel-topic">
                    <Sparkles size={14} className="topic-icon" />
                    {selectedGroup.group_type} • AI-powered communication
                  </p>
                </div>
              </div>
              <div className="chat-header-right">
                <button className="icon-button" title="Notifications">
                  <Bell size={20} />
                </button>
                <button className="icon-button" title="Pin messages">
                  <Pin size={20} />
                </button>
                <button 
                  className="icon-button" 
                  title="Toggle members"
                  onClick={() => setShowMembers(!showMembers)}
                >
                  <Users size={20} />
                </button>
                <button className="icon-button" title="More">
                  <MoreVertical size={20} />
                </button>
              </div>
            </header>

            {/* Messages Area */}
            <div className="messages-area">
              <div className="messages-container">
                {messages.map((message, index) => {
                  const isMyMessage = message.user.id === currentUser.id;
                  const isAIMessage = message.is_ai || false;
                  const aiAgent = message.ai_agent || 'unknown';
                  const showAvatar = index === 0 || messages[index - 1].user.id !== message.user.id;

                  return (
                    <div
                      key={message.id}
                      className={`message ${isMyMessage ? 'my-message' : 'other-message'} ${isAIMessage ? 'ai-message' : ''}`}
                    >
                      {!isMyMessage && showAvatar && (
                        <div className={`message-avatar ${isAIMessage ? 'ai-avatar' : ''}`}>
                          {isAIMessage ? <Bot size={16} /> : message.user.full_name.charAt(0).toUpperCase()}
                        </div>
                      )}
                      {!isMyMessage && !showAvatar && <div className="message-avatar-spacer" />}
                      
                      <div className="message-content">
                        {!isMyMessage && showAvatar && (
                          <div className="message-header">
                            <span className="message-author">
                              {isAIMessage ? 'AI Assistant' : message.user.full_name}
                            </span>
                            {isAIMessage && (
                              <span className="ai-badge">{aiAgent}</span>
                            )}
                            <span className="message-time">{formatTime(message.created_at)}</span>
                          </div>
                        )}
                        
                        <div className={`message-bubble ${isAIMessage ? 'ai-bubble' : ''}`}>
                          {isAIMessage ? (
                            <ReactMarkdown 
                              remarkPlugins={[remarkGfm]}
                              className="ai-markdown"
                            >
                              {message.content}
                            </ReactMarkdown>
                          ) : (
                            <p style={{ whiteSpace: 'pre-wrap' }}>{message.content}</p>
                          )}
                          
                          {message.attachments && message.attachments.length > 0 && (
                            <div className="message-attachments">
                              {message.attachments.map((att, i) => (
                                <div key={i} className="attachment">
                                  <Paperclip size={16} />
                                  <span>{att.name}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>

                        {message.reactions && Object.keys(message.reactions).length > 0 && (
                          <div className="message-reactions">
                            {Object.entries(message.reactions).map(([emoji, users]) => (
                              <button
                                key={emoji}
                                className="reaction"
                                onClick={() => reactToMessage(message.id, emoji)}
                              >
                                {emoji} {users.length}
                              </button>
                            ))}
                          </div>
                        )}

                        {isMyMessage && (
                          <span className="message-time-right">{formatTime(message.created_at)}</span>
                        )}
                      </div>
                    </div>
                  );
                })}
                <div ref={messagesEndRef} />
              </div>
            </div>

            {/* Message Input */}
            <div className="message-input-container">
              <button className="icon-button" onClick={() => fileInputRef.current?.click()}>
                <Paperclip size={20} />
              </button>
              <input
                ref={fileInputRef}
                type="file"
                style={{ display: 'none' }}
                onChange={(e) => console.log('File selected:', e.target.files?.[0])}
              />

              <div className="message-input-wrapper">
                <input
                  type="text"
                  className="message-input"
                  placeholder={`Message #${selectedGroup.name} (Type /ai for AI help)`}
                  value={newMessage}
                  onChange={(e) => setNewMessage(e.target.value)}
                  onKeyPress={handleKeyPress}
                />
                <button 
                  className="icon-button emoji-button"
                  onClick={() => setShowEmojiPicker(!showEmojiPicker)}
                >
                  <Smile size={20} />
                </button>
              </div>

              <button 
                className="send-button"
                onClick={sendMessage}
                disabled={!newMessage.trim()}
              >
                <Send size={20} />
              </button>

              {showEmojiPicker && (
                <div className="emoji-picker">
                  {quickReactions.map(({ label, value, icon: Icon }) => (
                    <button
                      key={value}
                      title={label}
                      onClick={() => {
                        setNewMessage(prev => `${prev}${value} `);
                        setShowEmojiPicker(false);
                      }}
                    >
                      <Icon size={16} />
                    </button>
                  ))}
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="no-channel-selected">
            <Hash size={48} />
            <h3>Select a channel</h3>
            <p>Choose a channel from the sidebar to start chatting</p>
          </div>
        )}
      </main>

      {/* Right Sidebar - Members List */}
      {showMembers && selectedGroup && (
        <aside className="members-sidebar">
          <div className="members-header">
            <Users size={18} />
            <span>Members</span>
          </div>
          <div className="members-list">
            <div className="members-section">
              <div className="members-section-header">
                <Circle size={10} fill="currentColor" /> Online — {members.filter(m => m.is_online).length}
              </div>
              {members.filter(m => m.is_online).map(member => (
                <div key={member.id} className="member-item">
                  <div className="member-avatar online">
                    {member.user.full_name.charAt(0).toUpperCase()}
                  </div>
                  <div className="member-info">
                    <div className="member-name">{member.user.full_name}</div>
                    <div className="member-role">{member.role}</div>
                  </div>
                </div>
              ))}
            </div>

            <div className="members-section">
              <div className="members-section-header">
                <Circle size={10} /> Offline — {members.filter(m => !m.is_online).length}
              </div>
              {members.filter(m => !m.is_online).map(member => (
                <div key={member.id} className="member-item offline">
                  <div className="member-avatar">
                    {member.user.full_name.charAt(0).toUpperCase()}
                  </div>
                  <div className="member-info">
                    <div className="member-name">{member.user.full_name}</div>
                    <div className="member-role">{member.role}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </aside>
      )}
    </div>
  );
};

export default GroupChat;
