import { createContext, useContext, useState, useEffect } from 'react';

const BitrixContext = createContext();

export const useBitrix = () => {
  const context = useContext(BitrixContext);
  if (!context) {
    throw new Error('useBitrix must be used within a BitrixProvider');
  }
  return context;
};

export const BitrixProvider = ({ children }) => {
  const [bitrixData, setBitrixData] = useState({
    portalId: null,
    userId: null,
    dealId: null,
    contactId: null,
    companyId: null,
    isLoaded: false
  });

  useEffect(() => {
    // Проверяем, запущено ли приложение в контексте Bitrix24
    if (window.BX24) {
      // Получаем данные из Bitrix24
      window.BX24.init(() => {
        const placement = window.BX24.placement.info();
        
        setBitrixData({
          portalId: window.BX24.getDomain(),
          userId: window.BX24.user.id,
          dealId: placement.options?.DEAL_ID || null,
          contactId: placement.options?.CONTACT_ID || null,
          companyId: placement.options?.COMPANY_ID || null,
          isLoaded: true
        });
      });
    } else {
      // Для разработки используем тестовые данные
      setBitrixData({
        portalId: 'test_portal.bitrix24.ru',
        userId: 'test_user_123',
        dealId: 'test_deal_456',
        contactId: 'test_contact_789',
        companyId: 'test_company_101',
        isLoaded: true
      });
    }
  }, []);

  const value = {
    ...bitrixData,
    isBitrix24: !!window.BX24
  };

  return (
    <BitrixContext.Provider value={value}>
      {children}
    </BitrixContext.Provider>
  );
};

export default BitrixProvider;

