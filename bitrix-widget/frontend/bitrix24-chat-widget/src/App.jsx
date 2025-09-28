import { useState } from 'react';
import ChatWidget from './components/ChatWidget.jsx';
import BitrixProvider from './components/BitrixContext.jsx';
import { Button } from '@/components/ui/button.jsx';
import './App.css';

function App() {
  const [isWidgetOpen, setIsWidgetOpen] = useState(true);

  return (
    <BitrixProvider>
      <div className="min-h-screen bg-gray-50 p-4">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-2xl font-bold text-center mb-8">
            Bitrix24 Chat Widget Demo
          </h1>
          
          {!isWidgetOpen && (
            <div className="text-center">
              <Button onClick={() => setIsWidgetOpen(true)}>
                Открыть чат-виджет
              </Button>
            </div>
          )}
          
          {isWidgetOpen && (
            <div className="flex justify-center">
              <ChatWidget onClose={() => setIsWidgetOpen(false)} />
            </div>
          )}
          
          <div className="mt-8 text-center text-sm text-gray-600">
            <p>Демонстрация виджета чата для Bitrix24</p>
            <p>Интеграция с n8n и Supabase</p>
          </div>
        </div>
      </div>
    </BitrixProvider>
  );
}

export default App;
