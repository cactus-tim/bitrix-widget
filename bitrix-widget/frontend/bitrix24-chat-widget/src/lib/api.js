const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

class ApiClient {
  constructor() {
    this.baseURL = API_BASE_URL;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  async sendMessage(messageRequest) {
    return this.request('/api/v1/message', {
      method: 'POST',
      body: JSON.stringify(messageRequest),
    });
  }

  async getThreadHistory(threadId, limit = 50) {
    return this.request(`/api/v1/history/${threadId}?limit=${limit}`);
  }

  async healthCheck() {
    return this.request('/health');
  }
}

export const apiClient = new ApiClient();

// Утилиты для создания запросов
export const createMessageRequest = ({
  messageId,
  threadId,
  portal,
  channel,
  payload,
  client = {
    locale: 'ru-RU',
    tz: 'Europe/Moscow',
    user_agent: navigator.userAgent
  }
}) => {
  return {
    message_id: messageId || crypto.randomUUID(),
    thread_id: threadId,
    timestamp: new Date().toISOString(),
    portal,
    channel,
    payload,
    client,
    security: {
      hmac_sha256: 'dummy_signature', // В реальном приложении должна быть настоящая подпись
      nonce: crypto.randomUUID()
    }
  };
};

export const createTextPayload = (text) => ({
  text
});

export const createAudioPayload = (base64Audio, mimeType) => ({
  audio: {
    mime: mimeType,
    base64: base64Audio
  }
});

export default apiClient;

