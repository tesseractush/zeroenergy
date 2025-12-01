import { useState, useEffect, useRef, useCallback } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, useSearchParams } from "react-router-dom";
import axios from "axios";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Toaster } from "@/components/ui/sonner";
import { toast } from "sonner";
import {
  Sun,
  Moon,
  Send,
  Zap,
  Check,
  Clock,
  CreditCard,
  Calendar,
  MapPin,
  FileText,
  Home,
  Sparkles,
  Menu,
  ChevronRight,
  Loader2,
  Building2,
  Wrench,
  SunMedium,
  Wind,
  CircleCheck,
  DollarSign
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const TIMELINE_ICONS = {
  1: Home,
  2: Wrench,
  3: FileText,
  4: MapPin,
  5: DollarSign,
  6: CreditCard,
  7: Calendar,
  8: CircleCheck
};

const SERVICE_ICONS = {
  ac: Wind,
  hvac: SunMedium,
  solar: Sun
};

// Theme Provider
const ThemeContext = ({ children }) => {
  const [theme, setTheme] = useState(() => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('theme') || 'light';
    }
    return 'light';
  });

  useEffect(() => {
    const root = window.document.documentElement;
    root.classList.remove('light', 'dark');
    root.classList.add(theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => prev === 'light' ? 'dark' : 'light');
  };

  return (
    <div className="min-h-screen bg-background">
      <ThemeToggle theme={theme} toggleTheme={toggleTheme} />
      {children}
    </div>
  );
};

const ThemeToggle = ({ theme, toggleTheme }) => (
  <button
    data-testid="theme-toggle"
    onClick={toggleTheme}
    className="fixed top-4 right-4 z-50 p-3 rounded-full bg-card border border-border shadow-lg hover:shadow-xl transition-all duration-300 hover:-translate-y-0.5"
  >
    {theme === 'light' ? (
      <Moon className="w-5 h-5 text-foreground" />
    ) : (
      <Sun className="w-5 h-5 text-primary" />
    )}
  </button>
);

// Timeline Component
const Timeline = ({ steps, currentStep, onStepClick, collectedData }) => {
  return (
    <div className="flex flex-col space-y-6 relative pl-10">
      <div className="absolute left-[15px] top-4 bottom-4 w-0.5 bg-border/50" />
      {steps.map((step, index) => {
        const Icon = TIMELINE_ICONS[step.id] || Circle;
        const isCompleted = step.id < currentStep;
        const isActive = step.id === currentStep;
        const isPending = step.id > currentStep;

        return (
          <div
            key={step.id}
            data-testid={`timeline-step-${step.id}`}
            className={`relative flex items-start gap-3 cursor-pointer group transition-opacity duration-200 ${isPending ? 'opacity-50' : ''}`}
            onClick={() => isCompleted && onStepClick(step.id)}
          >
            <div
              className={`absolute -left-[25px] w-8 h-8 rounded-full flex items-center justify-center ring-4 ring-background transition-all duration-300 ${
                isActive
                  ? 'bg-primary animate-pulse-glow'
                  : isCompleted
                  ? 'bg-primary/70'
                  : 'bg-muted border-2 border-border'
              }`}
            >
              {isCompleted ? (
                <Check className="w-4 h-4 text-primary-foreground" />
              ) : (
                <Icon className={`w-4 h-4 ${isActive ? 'text-primary-foreground' : 'text-muted-foreground'}`} />
              )}
            </div>
            <div className="pt-1 min-w-0">
              <p className={`font-semibold text-sm font-['Space_Grotesk'] ${
                isActive ? 'text-primary' : isCompleted ? 'text-foreground' : 'text-muted-foreground'
              }`}>
                {step.name}
              </p>
              <p className="text-xs text-muted-foreground mt-0.5">
                {step.description}
              </p>
            </div>
          </div>
        );
      })}
    </div>
  );
};

const Circle = ({ className }) => <div className={`w-2 h-2 rounded-full bg-current ${className}`} />;

// Chat Bubble Component
const ChatBubble = ({ message, isBot, timestamp }) => {
  return (
    <div
      data-testid={isBot ? 'chat-bubble-bot' : 'chat-bubble-user'}
      className={`flex ${isBot ? 'justify-start' : 'justify-end'} animate-slide-in`}
    >
      <div className={`flex gap-3 max-w-[85%] ${isBot ? '' : 'flex-row-reverse'}`}>
        {isBot && (
          <div className="flex-shrink-0 w-9 h-9 rounded-full bg-primary/10 flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-primary" />
          </div>
        )}
        <div
          className={`p-4 shadow-sm ${
            isBot
              ? 'bg-secondary text-secondary-foreground chat-bubble-bot'
              : 'bg-primary text-primary-foreground chat-bubble-user'
          }`}
        >
          <p className="text-sm leading-relaxed whitespace-pre-wrap">{message}</p>
          {timestamp && (
            <p className={`text-xs mt-2 ${isBot ? 'text-muted-foreground' : 'text-primary-foreground/70'}`}>
              {new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

// Typing Indicator
const TypingIndicator = () => (
  <div className="flex justify-start animate-slide-in">
    <div className="flex gap-3 max-w-[85%]">
      <div className="flex-shrink-0 w-9 h-9 rounded-full bg-primary/10 flex items-center justify-center">
        <Sparkles className="w-5 h-5 text-primary" />
      </div>
      <div className="bg-secondary text-secondary-foreground chat-bubble-bot p-4 shadow-sm">
        <div className="flex gap-1">
          <span className="typing-dot w-2 h-2 bg-muted-foreground rounded-full" />
          <span className="typing-dot w-2 h-2 bg-muted-foreground rounded-full" />
          <span className="typing-dot w-2 h-2 bg-muted-foreground rounded-full" />
        </div>
      </div>
    </div>
  </div>
);

// Quote Card Component
const QuoteCard = ({ quote, onAccept, isProcessing }) => {
  if (!quote) return null;

  const serviceLabels = {
    ac: 'AC Installation',
    hvac: 'HVAC Installation',
    solar: 'Solar Panel Installation'
  };

  return (
    <Card data-testid="quote-card" className="border-primary/30 hover:border-primary/60 transition-colors duration-300 shadow-lg dark:shadow-[0_0_15px_rgba(0,255,148,0.1)]">
      <CardHeader className="pb-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-xl font-['Space_Grotesk'] flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary" />
            Your Quote
          </CardTitle>
          <Badge variant="outline" className="text-primary border-primary">
            {quote.status === 'paid' ? 'Paid' : 'Pending'}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Service</span>
            <span className="font-semibold font-['Space_Grotesk']">
              {serviceLabels[quote.service_type] || quote.service_type}
            </span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Property Type</span>
            <span className="font-semibold font-['Space_Grotesk'] capitalize">
              {quote.property_type}
            </span>
          </div>
          <Separator />
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Base Installation</span>
            <span className="font-['Space_Grotesk']">${quote.base_cost?.toFixed(2)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Equipment</span>
            <span className="font-['Space_Grotesk']">${quote.equipment_cost?.toFixed(2)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Labor</span>
            <span className="font-['Space_Grotesk']">${quote.labor_cost?.toFixed(2)}</span>
          </div>
          <Separator />
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Tax (8%)</span>
            <span className="font-['Space_Grotesk']">${quote.tax?.toFixed(2)}</span>
          </div>
          <div className="flex justify-between items-center pt-2">
            <span className="text-lg font-semibold">Total</span>
            <span className="text-2xl font-bold text-primary font-['Space_Grotesk']">
              ${quote.total?.toFixed(2)}
            </span>
          </div>
        </div>
        {quote.status !== 'paid' && (
          <Button
            data-testid="accept-quote-btn"
            onClick={onAccept}
            disabled={isProcessing}
            className="w-full mt-4 bg-primary text-primary-foreground hover:bg-primary/90 shadow-[0_0_15px_rgba(16,185,129,0.3)] dark:shadow-[0_0_20px_rgba(0,255,148,0.4)] transition-all duration-300"
          >
            {isProcessing ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <CreditCard className="w-4 h-4 mr-2" />
                Accept & Pay
              </>
            )}
          </Button>
        )}
      </CardContent>
    </Card>
  );
};

// Quick Reply Chips
const QuickReplies = ({ options, onSelect }) => (
  <div className="flex flex-wrap gap-2 mt-4">
    {options.map((option, index) => (
      <Button
        key={index}
        data-testid={`quick-reply-${index}`}
        variant="outline"
        size="sm"
        onClick={() => onSelect(option)}
        className="hover:bg-primary/10 hover:text-primary hover:border-primary transition-colors duration-200"
      >
        {option}
      </Button>
    ))}
  </div>
);

// Main Chat Interface
const ChatInterface = () => {
  const [searchParams] = useSearchParams();
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [currentStep, setCurrentStep] = useState(1);
  const [timelineSteps, setTimelineSteps] = useState([]);
  const [collectedData, setCollectedData] = useState({});
  const [quote, setQuote] = useState(null);
  const [isPaymentProcessing, setIsPaymentProcessing] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // Check for payment return
  useEffect(() => {
    const paymentStatus = searchParams.get('payment');
    const stripeSessionId = searchParams.get('session_id');

    if (paymentStatus === 'success' && stripeSessionId) {
      pollPaymentStatus(stripeSessionId);
    } else if (paymentStatus === 'cancelled') {
      toast.error('Payment was cancelled. Please try again.');
    }
  }, [searchParams]);

  // Initialize session
  useEffect(() => {
    const initSession = async () => {
      try {
        const storedSessionId = localStorage.getItem('booking_session_id');
        if (storedSessionId) {
          const response = await axios.get(`${API}/chat/session/${storedSessionId}`);
          setSessionId(response.data.session_id);
          setMessages(response.data.messages || []);
          setCurrentStep(response.data.current_step);
          setTimelineSteps(response.data.timeline_steps);
          setCollectedData(response.data.collected_data || {});
          if (response.data.quote) {
            setQuote(response.data.quote);
          }
        } else {
          await startNewSession();
        }
      } catch (error) {
        console.error('Error initializing session:', error);
        await startNewSession();
      }
    };

    initSession();
  }, []);

  const startNewSession = async () => {
    try {
      const response = await axios.post(`${API}/chat/message`, {
        message: 'Hello'
      });
      setSessionId(response.data.session_id);
      localStorage.setItem('booking_session_id', response.data.session_id);
      setMessages([{
        role: 'assistant',
        content: response.data.bot_message,
        timestamp: new Date().toISOString()
      }]);
      setCurrentStep(response.data.current_step);
      setTimelineSteps(response.data.timeline_steps);
    } catch (error) {
      console.error('Error starting session:', error);
      setMessages([{
        role: 'assistant',
        content: "Welcome! I'm here to help you book your installation. What type of service do you need - AC, HVAC, or Solar Panel installation?",
        timestamp: new Date().toISOString()
      }]);
    }
  };

  const sendMessage = async (messageText = inputValue) => {
    if (!messageText.trim()) return;

    const userMessage = {
      role: 'user',
      content: messageText,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsTyping(true);

    try {
      const response = await axios.post(`${API}/chat/message`, {
        session_id: sessionId,
        message: messageText
      });

      if (!sessionId) {
        setSessionId(response.data.session_id);
        localStorage.setItem('booking_session_id', response.data.session_id);
      }

      const botMessage = {
        role: 'assistant',
        content: response.data.bot_message,
        timestamp: new Date().toISOString()
      };

      setMessages(prev => [...prev, botMessage]);
      setCurrentStep(response.data.current_step);
      setTimelineSteps(response.data.timeline_steps);
      setCollectedData(response.data.collected_data || {});

      if (response.data.quote) {
        setQuote(response.data.quote);
      }
    } catch (error) {
      console.error('Error sending message:', error);
      toast.error('Failed to send message. Please try again.');
    } finally {
      setIsTyping(false);
    }
  };

  const handleAcceptQuote = async () => {
    if (!quote) return;

    setIsPaymentProcessing(true);
    try {
      const response = await axios.post(`${API}/payment/create-session`, {
        session_id: sessionId,
        quote_id: quote.id,
        origin_url: window.location.origin
      });

      if (response.data.url) {
        window.location.href = response.data.url;
      }
    } catch (error) {
      console.error('Error creating payment session:', error);
      toast.error('Failed to initiate payment. Please try again.');
    } finally {
      setIsPaymentProcessing(false);
    }
  };

  const pollPaymentStatus = async (stripeSessionId, attempts = 0) => {
    const maxAttempts = 5;
    const pollInterval = 2000;

    if (attempts >= maxAttempts) {
      toast.info('Payment verification taking longer than expected. Please check your email for confirmation.');
      return;
    }

    try {
      const response = await axios.get(`${API}/payment/status/${stripeSessionId}`);

      if (response.data.payment_status === 'paid') {
        toast.success('Payment successful! Let\'s schedule your installation.');
        setCurrentStep(7);
        setQuote(prev => prev ? { ...prev, status: 'paid' } : null);
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: 'Payment confirmed! Now let\'s schedule your installation. What date and time works best for you?',
          timestamp: new Date().toISOString()
        }]);
        // Clear URL params
        window.history.replaceState({}, '', window.location.pathname);
      } else if (response.data.status === 'expired') {
        toast.error('Payment session expired. Please try again.');
      } else {
        setTimeout(() => pollPaymentStatus(stripeSessionId, attempts + 1), pollInterval);
      }
    } catch (error) {
      console.error('Error checking payment status:', error);
      setTimeout(() => pollPaymentStatus(stripeSessionId, attempts + 1), pollInterval);
    }
  };

  const handleStepClick = (stepId) => {
    // Allow navigating to completed steps to review
    if (stepId < currentStep) {
      toast.info(`Viewing step ${stepId}: ${timelineSteps.find(s => s.id === stepId)?.name}`);
    }
  };

  const getQuickReplies = () => {
    switch (currentStep) {
      case 1:
        return ['AC Installation', 'HVAC Installation', 'Solar Panel Installation'];
      case 2:
        return ['Residential', 'Commercial'];
      case 7:
        return ['Tomorrow 9 AM', 'This Weekend', 'Next Week'];
      default:
        return [];
    }
  };

  const quickReplies = getQuickReplies();

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-72 xl:w-80 border-r border-border/40 bg-background/95 backdrop-blur-xl h-screen overflow-auto flex-shrink-0">
        <div className="p-5">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Zap className="w-6 h-6 text-primary-foreground" />
            </div>
            <div>
              <h1 className="font-bold text-lg font-['Space_Grotesk']">InstallBot</h1>
              <p className="text-xs text-muted-foreground">Your Booking Assistant</p>
            </div>
          </div>
          <Timeline
            steps={timelineSteps}
            currentStep={currentStep}
            onStepClick={handleStepClick}
            collectedData={collectedData}
          />
        </div>
      </aside>

      {/* Mobile Header */}
      <div className="lg:hidden fixed top-0 left-0 right-0 h-16 border-b border-border/40 bg-background/95 backdrop-blur-xl z-30 flex items-center px-4">
        <Sheet open={sidebarOpen} onOpenChange={setSidebarOpen}>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" data-testid="mobile-menu-btn">
              <Menu className="w-5 h-5" />
            </Button>
          </SheetTrigger>
          <SheetContent side="left" className="w-80 p-6">
            <div className="flex items-center gap-3 mb-8">
              <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
                <Zap className="w-6 h-6 text-primary-foreground" />
              </div>
              <div>
                <h1 className="font-bold text-lg font-['Space_Grotesk']">InstallBot</h1>
                <p className="text-xs text-muted-foreground">Your Booking Assistant</p>
              </div>
            </div>
            <Timeline
              steps={timelineSteps}
              currentStep={currentStep}
              onStepClick={handleStepClick}
              collectedData={collectedData}
            />
          </SheetContent>
        </Sheet>
        <div className="flex-1 flex items-center justify-center gap-2">
          <span className="font-semibold font-['Space_Grotesk']">Step {currentStep}:</span>
          <span className="text-muted-foreground text-sm">
            {timelineSteps.find(s => s.id === currentStep)?.name || 'Loading...'}
          </span>
        </div>
      </div>

      {/* Main Chat Area */}
      <main className="flex-1 flex flex-col h-screen lg:h-screen pt-16 lg:pt-0">
        <div className="flex-1 overflow-hidden flex">
          {/* Chat Messages */}
          <div className="flex-1 flex flex-col">
            <ScrollArea className="flex-1 p-4 lg:p-6">
              <div className="max-w-3xl mx-auto space-y-4">
                {messages.map((msg, index) => (
                  <ChatBubble
                    key={index}
                    message={msg.content}
                    isBot={msg.role === 'assistant'}
                    timestamp={msg.timestamp}
                  />
                ))}
                {isTyping && <TypingIndicator />}
                <div ref={messagesEndRef} />
              </div>
            </ScrollArea>

            {/* Quick Replies */}
            {quickReplies.length > 0 && (
              <div className="px-4 lg:px-6 pb-2">
                <div className="max-w-3xl mx-auto">
                  <QuickReplies options={quickReplies} onSelect={(option) => sendMessage(option)} />
                </div>
              </div>
            )}

            {/* Input Area */}
            <div className="p-4 lg:p-6 border-t border-border/40 bg-background/80 backdrop-blur-sm">
              <div className="max-w-3xl mx-auto">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    sendMessage();
                  }}
                  className="flex gap-3"
                >
                  <Input
                    ref={inputRef}
                    data-testid="chat-input"
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    placeholder="Type your message..."
                    className="flex-1 bg-card border-border focus:border-primary focus:ring-primary"
                    disabled={isTyping}
                  />
                  <Button
                    type="submit"
                    data-testid="send-message-btn"
                    disabled={!inputValue.trim() || isTyping}
                    className="bg-primary text-primary-foreground hover:bg-primary/90 shadow-[0_0_10px_rgba(16,185,129,0.2)] dark:shadow-[0_0_15px_rgba(0,255,148,0.3)] transition-all duration-300"
                  >
                    {isTyping ? (
                      <Loader2 className="w-5 h-5 animate-spin" />
                    ) : (
                      <Send className="w-5 h-5" />
                    )}
                  </Button>
                </form>
              </div>
            </div>
          </div>

          {/* Quote Sidebar (Desktop) */}
          {quote && currentStep >= 5 && (
            <aside className="hidden xl:block w-96 border-l border-border/40 p-6 overflow-auto bg-background/50">
              <QuoteCard
                quote={quote}
                onAccept={handleAcceptQuote}
                isProcessing={isPaymentProcessing}
              />
            </aside>
          )}
        </div>

        {/* Quote Card Mobile/Tablet */}
        {quote && currentStep >= 5 && (
          <div className="xl:hidden p-4 border-t border-border/40">
            <QuoteCard
              quote={quote}
              onAccept={handleAcceptQuote}
              isProcessing={isPaymentProcessing}
            />
          </div>
        )}
      </main>

      <Toaster position="top-center" richColors />
    </div>
  );
};

function App() {
  return (
    <ThemeContext>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<ChatInterface />} />
        </Routes>
      </BrowserRouter>
    </ThemeContext>
  );
}

export default App;
