import { useState, useEffect, useRef } from 'react';
import { Button } from '@/components/ui/button.jsx';
import { Input } from '@/components/ui/input.jsx';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card.jsx';
import { ScrollArea } from '@/components/ui/scroll-area.jsx';
import { Mic, MicOff, Send, X, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils.js';

const API_BASE_URL = 'http://localhost:8000';

// Визуальные состояния согласно PRD
const WIDGET_STATES = {
  IDLE: 'idle',
  RECORDING: 'recording',
  UPLOADING: 'uploading',
  WAITING: 'waiting',
  ANSWERED: 'answered',
  FAILED: 'failed'
};

const ChatWidget = ({ 
  portalId = 'test_portal',
  userId = 'test_user',
  dealId = 'test_deal',
  contactId = 'test_contact',
  companyId = 'test_company',
  onClose 
}) => {
  const [state, setState] = useState(WIDGET_STATES.IDLE);
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [mediaRecorder, setMediaRecorder] = useState(null);
  const [audioChunks, setAudioChunks] = useState([]);
  const [error, setError] = useState(null);
  
  const messagesEndRef = useRef(null);
  const threadId = `deal-${dealId}`;

  // Автоскролл к последнему сообщению
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Загрузка истории сообщений при открытии
  useEffect(() => {
    loadMessageHistory();
  }, []);

  const loadMessageHistory = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/history/${threadId}`);
      if (response.ok) {
        const data = await response.json();
        // Проверяем, что данные корректны и есть массив сообщений
        if (data && data.messages && Array.isArray(data.messages)) {
          const formattedMessages = [];
          
          data.messages
            .filter(msg => msg && msg.message_id && msg.request) // Фильтруем некорректные сообщения
            .forEach(msg => {
              // Добавляем сообщение пользователя
              const userMessage = {
                id: msg.message_id,
                type: msg.channel || 'text',
                content: msg.request?.payload?.text || (msg.channel === 'voice' ? 'Голосовое сообщение' : 'Сообщение'),
                timestamp: new Date(msg.timestamp),
                isUser: true
              };
              formattedMessages.push(userMessage);
              
              // Если есть ответ ассистента, добавляем его как отдельное сообщение
              if (msg.response?.reply?.text) {
                const assistantMessage = {
                  id: `${msg.message_id}_response`,
                  type: 'text',
                  content: msg.response.reply.text,
                  timestamp: new Date(msg.timestamp),
                  isUser: false
                };
                formattedMessages.push(assistantMessage);
              }
            });
          
          setMessages(formattedMessages);
        }
      }
    } catch (error) {
      console.error('Error loading message history:', error);
      // При ошибке загрузки истории просто оставляем пустой массив сообщений
      setMessages([]);
    }
  };

  const generateMessageId = () => {
    return crypto.randomUUID();
  };

  const generateNonce = () => {
    return crypto.randomUUID();
  };

  const sendMessage = async (payload, channel = 'text') => {
    setState(WIDGET_STATES.UPLOADING);
    setError(null);

    const messageId = generateMessageId();
    const nonce = generateNonce();
    
    const messageRequest = {
      message_id: messageId,
      thread_id: threadId,
      timestamp: new Date().toISOString(),
      portal: {
        portal_id: portalId,
        user_id: userId,
        deal_id: dealId,
        contact_id: contactId,
        company_id: companyId
      },
      channel,
      payload,
      client: {
        locale: 'ru-RU',
        tz: 'Europe/Moscow',
        user_agent: navigator.userAgent
      },
      security: {
        hmac_sha256: 'dummy_signature', // В реальном приложении должна быть настоящая подпись
        nonce
      }
    };

    // Добавляем сообщение пользователя в чат
    const userMessage = {
      id: messageId,
      type: channel,
      content: payload.text || 'Голосовое сообщение',
      timestamp: new Date(),
      isUser: true
    };
    setMessages(prev => [...prev, userMessage]);

    setState(WIDGET_STATES.WAITING);

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(messageRequest)
      });

      // ДОБАВЛЯЕМ РАСШИРЕННОЕ ЛОГИРОВАНИЕ
      console.log('=== API RESPONSE DEBUG ===');
      console.log('Response status:', response.status);
      console.log('Response ok:', response.ok);
      console.log('Response headers:', Object.fromEntries(response.headers.entries()));

      const responseData = await response.json();
      console.log('Response data:', responseData);
      console.log('Response data status:', responseData.status);
      console.log('Response data reply:', responseData.reply);
      console.log('=== END DEBUG ===');

      // ИСПРАВЛЕННАЯ ЛОГИКА ОБРАБОТКИ ОТВЕТА
      if (response.ok) {
        // Проверяем статус в данных ответа
        if (responseData.status === 'ok') {
          console.log('SUCCESS: Both response.ok and responseData.status are ok');
          
          // Извлекаем текст ответа с различными вариантами структуры
          let replyText = 'Ответ получен'; // fallback
          
          if (responseData.reply) {
            if (typeof responseData.reply === 'string') {
              replyText = responseData.reply;
            } else if (responseData.reply.text) {
              replyText = responseData.reply.text;
            } else if (responseData.reply.message) {
              replyText = responseData.reply.message;
            } else if (responseData.reply.content) {
              replyText = responseData.reply.content;
            } else {
              console.log('Reply exists but no text found:', responseData.reply);
              replyText = JSON.stringify(responseData.reply); // показываем что есть
            }
          } else {
            console.log('No reply field in response');
          }

          // Добавляем ответ ассистента
          const assistantMessage = {
            id: responseData.message_id,
            type: 'text',
            content: replyText,
            timestamp: new Date(),
            isUser: false
          };
          setMessages(prev => [...prev, assistantMessage]);
          setState(WIDGET_STATES.ANSWERED);
        } else {
          console.log('ERROR: responseData.status is not ok:', responseData.status);
          throw new Error(responseData.error?.message || `API returned status: ${responseData.status}`);
        }
      } else {
        console.log('ERROR: response.ok is false');
        throw new Error(responseData.error?.message || `HTTP ${response.status}: ${response.statusText}`);
      }
    } catch (error) {
      console.error('Error sending message:', error);
      setError(error.message);
      setState(WIDGET_STATES.FAILED);
    }

    // Возвращаемся в состояние idle через 2 секунды
    setTimeout(() => {
      setState(WIDGET_STATES.IDLE);
    }, 2000);
  };

  const handleSendText = () => {
    if (!inputText.trim()) return;
    
    sendMessage({ text: inputText.trim() }, 'text');
    setInputText('');
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendText();
    }
  };

  const startRecording = async () => {
    try {
      // Проверяем поддержку MediaDevices API
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Ваш браузер не поддерживает запись аудио');
      }

      // Проверяем поддержку MediaRecorder
      if (!window.MediaRecorder) {
        throw new Error('Ваш браузер не поддерживает MediaRecorder');
      }

      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 44100
        }
      });

      // Определяем поддерживаемый MIME тип
      let mimeType = 'audio/webm;codecs=opus';
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/webm';
        if (!MediaRecorder.isTypeSupported(mimeType)) {
          mimeType = 'audio/mp4';
          if (!MediaRecorder.isTypeSupported(mimeType)) {
            mimeType = ''; // Используем по умолчанию
          }
        }
      }

      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      
      const chunks = [];
      
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunks.push(event.data);
        }
      };
      
      recorder.onstop = () => {
        const audioBlob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
        const reader = new FileReader();
        reader.onloadend = () => {
          const base64Audio = reader.result.split(',')[1];
          sendMessage({
            audio: {
              mime: recorder.mimeType || 'audio/webm',
              base64: base64Audio
            }
          }, 'voice');
        };
        reader.readAsDataURL(audioBlob);
        
        // Останавливаем все треки
        stream.getTracks().forEach(track => track.stop());
      };

      recorder.onerror = (event) => {
        console.error('MediaRecorder error:', event.error);
        setError('Ошибка при записи аудио');
        setState(WIDGET_STATES.FAILED);
        stream.getTracks().forEach(track => track.stop());
      };
      
      setMediaRecorder(recorder);
      setAudioChunks(chunks);
      recorder.start();
      setIsRecording(true);
      setState(WIDGET_STATES.RECORDING);
    } catch (error) {
      console.error('Error starting recording:', error);
      let errorMessage = 'Не удалось записать голос';
      
      if (error.name === 'NotAllowedError') {
        errorMessage = 'Доступ к микрофону запрещен. Разрешите доступ в настройках браузера';
      } else if (error.name === 'NotFoundError') {
        errorMessage = 'Микрофон не найден. Подключите микрофон и попробуйте снова';
      } else if (error.name === 'NotSupportedError') {
        errorMessage = 'Ваш браузер не поддерживает запись аудио';
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      setError(errorMessage);
      setState(WIDGET_STATES.FAILED);
      
      // Возвращаемся в состояние idle через 3 секунды
      setTimeout(() => {
        setState(WIDGET_STATES.IDLE);
        setError(null);
      }, 3000);
    }
  };

  const stopRecording = () => {
    if (mediaRecorder && mediaRecorder.state === 'recording') {
      mediaRecorder.stop();
      setIsRecording(false);
      setState(WIDGET_STATES.UPLOADING);
    }
  };

  const retryLastMessage = () => {
    if (messages.length > 0) {
      const lastUserMessage = [...messages].reverse().find(msg => msg.isUser);
      if (lastUserMessage) {
        if (lastUserMessage.type === 'text') {
          sendMessage({ text: lastUserMessage.content }, 'text');
        } else {
          // Для голосовых сообщений просто показываем ошибку
          setError('Повторная отправка голосовых сообщений не поддерживается');
        }
      }
    }
  };

  const getStateIndicator = () => {
    switch (state) {
      case WIDGET_STATES.RECORDING:
        return <div className="flex items-center text-red-500"><Mic className="w-4 h-4 mr-1" />Запись...</div>;
      case WIDGET_STATES.UPLOADING:
        return <div className="flex items-center text-blue-500"><Loader2 className="w-4 h-4 mr-1 animate-spin" />Отправка...</div>;
      case WIDGET_STATES.WAITING:
        return <div className="flex items-center text-yellow-500"><Loader2 className="w-4 h-4 mr-1 animate-spin" />Ожидание ответа...</div>;
      case WIDGET_STATES.ANSWERED:
        return <div className="flex items-center text-green-500">Ответ получен</div>;
      case WIDGET_STATES.FAILED:
        return <div className="flex items-center text-red-500">Ошибка</div>;
      default:
        return null;
    }
  };

  return (
    <Card className="w-full max-w-md mx-auto h-96 flex flex-col">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">ИИ-Ассистент</CardTitle>
        <Button variant="ghost" size="sm" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </CardHeader>
      
      <CardContent className="flex-1 flex flex-col p-3 space-y-3 min-h-0">
        {/* Область сообщений */}
        <ScrollArea className="flex-1 min-h-0 max-h-64 pr-3">
          <div className="space-y-2">
            {messages.map((message) => (
              <div
                key={message.id}
                className={cn(
                  "flex",
                  message.isUser ? "justify-end" : "justify-start"
                )}
              >
                <div
                  className={cn(
                    "max-w-[80%] rounded-lg px-3 py-2 text-sm",
                    message.isUser
                      ? "bg-primary text-primary-foreground"
                      : "bg-muted text-muted-foreground"
                  )}
                >
                  {message.content}
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
        </ScrollArea>

        {/* Индикатор состояния */}
        {getStateIndicator() && (
          <div className="text-xs text-center py-1">
            {getStateIndicator()}
          </div>
        )}

        {/* Ошибка */}
        {error && (
          <div className="text-xs text-red-500 text-center py-1">
            {error}
            <Button 
              variant="link" 
              size="sm" 
              className="ml-2 h-auto p-0 text-xs"
              onClick={retryLastMessage}
            >
              Отправить снова
            </Button>
          </div>
        )}

        {/* Поле ввода и кнопки */}
        <div className="flex space-x-2">
          <Input
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Введите сообщение..."
            disabled={state !== WIDGET_STATES.IDLE}
            className="flex-1"
          />
          
          <Button
            variant={isRecording ? "destructive" : "outline"}
            size="sm"
            onClick={isRecording ? stopRecording : startRecording}
            disabled={state !== WIDGET_STATES.IDLE && state !== WIDGET_STATES.RECORDING}
          >
            {isRecording ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
          </Button>
          
          <Button
            onClick={handleSendText}
            disabled={!inputText.trim() || state !== WIDGET_STATES.IDLE}
            size="sm"
          >
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};

export default ChatWidget;
