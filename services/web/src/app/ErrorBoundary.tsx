import { Alert, Box, Button, Code, Stack } from "@chakra-ui/react";
import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
  componentStack: string | null;
}

/**
 * Top-level catch-all for unhandled React render errors (spec §10
 * "Catastrophic errors"). Per-panel hooks normalise their own errors and
 * never bubble here; this is the safety net for genuinely unexpected
 * exceptions inside the render tree.
 */
export class ErrorBoundary extends Component<Props, State> {
  override state: State = { error: null, componentStack: null };

  static getDerivedStateFromError(error: Error): State {
    return { error, componentStack: null };
  }

  override componentDidCatch(error: Error, info: ErrorInfo): void {
    this.setState({ error, componentStack: info.componentStack ?? null });
    console.error("[ErrorBoundary]", { name: error.name, message: error.message });
  }

  private reload = (): void => {
    window.location.reload();
  };

  override render(): ReactNode {
    if (!this.state.error) return this.props.children;
    return (
      <Box p={6} maxW="container.md" mx="auto">
        <Stack gap={3}>
          <Alert.Root status="error">
            <Alert.Indicator />
            <Alert.Content>
              <Alert.Title>Something went wrong</Alert.Title>
              <Alert.Description>{this.state.error.message}</Alert.Description>
            </Alert.Content>
            <Button size="sm" onClick={this.reload}>Reload</Button>
          </Alert.Root>
          {this.state.componentStack !== null && (
            <details>
              <summary>Stack</summary>
              <Code as="pre" whiteSpace="pre-wrap" fontSize="xs" p={3}>
                {this.state.componentStack}
              </Code>
            </details>
          )}
        </Stack>
      </Box>
    );
  }
}
