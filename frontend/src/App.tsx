import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom"

import { AuthProvider } from "@/components/AuthProvider"
import { GuestRoute } from "@/components/GuestRoute"
import { ProtectedRoute } from "@/components/ProtectedRoute"
import { PublicRoute } from "@/components/PublicRoute"
import { TooltipProvider } from "@/components/ui/tooltip"
import { ChatLayoutPage } from "@/pages/chat/ChatLayoutPage"
import { ChatThreadPage } from "@/pages/chat/ChatThreadPage"
import { NewChatPage } from "@/pages/chat/NewChatPage"
import { SignInPage } from "@/pages/SignInPage"
import { SignUpPage } from "@/pages/SignUpPage"

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <TooltipProvider>
          <Routes>
            <Route element={<GuestRoute />}>
              <Route path="/login" element={<PublicRoute children={<SignInPage />} />} />
              <Route path="/signup" element={<PublicRoute children={<SignUpPage />} />} />
            </Route>
            <Route element={<ProtectedRoute />}>
              <Route element={<ChatLayoutPage />}>
                <Route index element={<NewChatPage />} />
                <Route path="chats/:threadId" element={<ChatThreadPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </TooltipProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
