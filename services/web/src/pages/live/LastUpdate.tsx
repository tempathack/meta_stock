import { Text, type TextProps } from "@chakra-ui/react";

export function LastUpdate({ ts, ...rest }: { ts: number | null } & TextProps) {
  const label =
    ts == null
      ? "Last update: —"
      : `Last update: ${new Date(ts).toLocaleTimeString()}`;
  return (
    <Text
      fontSize="xs"
      color="fg.muted"
      {...(ts != null && { title: new Date(ts).toISOString() })}
      {...rest}
    >
      {label}
    </Text>
  );
}
