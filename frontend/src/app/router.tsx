import type { RouteObject } from "react-router";
import { AppShell } from "../components/layout/AppShell";
import { JoinPage } from "../features/auth/JoinPage";
import { ForgotPasswordPage, ResetPasswordPage } from "../features/auth/PasswordResetPages";
import { SignInPage } from "../features/auth/SignInPage";
import { VerifyEmailPage } from "../features/auth/VerifyEmailPage";
import { ProfileFormPage } from "../features/profiles/ProfileFormPage";
import { MyProfileRedirect, ProfilePage } from "../features/profiles/ProfilePage";
import { NotFoundPage } from "./NotFoundPage";
import { AccountPage } from "../features/accounts/AccountPage";
import { DecisionPage } from "../features/moderation/DecisionPage";
import { ModerationPage } from "../features/moderation/ModerationPage";
import { SuspensionAppealPage } from "../features/moderation/SuspensionAppealPage";
import { BookmarksPage } from "../features/posts/BookmarksPage";
import { ComposePage } from "../features/posts/ComposePage";
import { HomePage } from "../features/posts/HomePage";
import { PostPage } from "../features/posts/PostPage";
import { CommunitiesPage } from "../features/communities/CommunitiesPage";
import { CommunityPage } from "../features/communities/CommunityPage";
import { AskPage } from "../features/questions/AskPage";
import { QuestionPage } from "../features/questions/QuestionPage";
import { QuestionsPage } from "../features/questions/QuestionsPage";
import { NotificationsPage } from "../features/notifications/NotificationsPage";
import { SearchPage } from "../features/search/SearchPage";
import { CopyrightNoticePage } from "../features/copyright/CopyrightNoticePage";
import { LibraryPage } from "../features/resources/LibraryPage";
import { ResourcePage } from "../features/resources/ResourcePage";
import { UploadPage } from "../features/resources/UploadPage";

// Every page lives in src/features/, one folder per feature.
export const routes: RouteObject[] = [
  {
    element: <AppShell />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "search", element: <SearchPage /> },
      { path: "communities", element: <CommunitiesPage /> },
      { path: "c/:slug", element: <CommunityPage /> },
      { path: "questions", element: <QuestionsPage /> },
      { path: "questions/ask", element: <AskPage /> },
      { path: "q/:questionId", element: <QuestionPage /> },
      { path: "library", element: <LibraryPage /> },
      { path: "library/upload", element: <UploadPage /> },
      { path: "r/:resourceId", element: <ResourcePage /> },
      { path: "copyright", element: <CopyrightNoticePage /> },
      { path: "notifications", element: <NotificationsPage /> },
      { path: "compose", element: <ComposePage /> },
      { path: "p/:postId", element: <PostPage /> },
      { path: "bookmarks", element: <BookmarksPage /> },
      { path: "moderation", element: <ModerationPage /> },
      { path: "decisions/:actionId", element: <DecisionPage /> },
      { path: "appeal", element: <SuspensionAppealPage /> },
      { path: "account", element: <AccountPage /> },
      { path: "sign-in", element: <SignInPage /> },
      { path: "join", element: <JoinPage /> },
      { path: "verify-email", element: <VerifyEmailPage /> },
      { path: "forgot-password", element: <ForgotPasswordPage /> },
      { path: "reset-password", element: <ResetPasswordPage /> },
      { path: "welcome", element: <ProfileFormPage mode="welcome" /> },
      { path: "profile", element: <MyProfileRedirect /> },
      { path: "profile/edit", element: <ProfileFormPage mode="edit" /> },
      { path: "u/:username", element: <ProfilePage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
