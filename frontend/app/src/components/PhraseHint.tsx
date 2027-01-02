import { Text } from '@radix-ui/themes';

/** What quotation marks do in a search of bills. */
export function PhraseHint() {
  return (
    <Text as="p" size="1" color="gray" mt="2">
      Put words in quotes to find them together and in that order, such as &ldquo;clean water act&rdquo;. Word endings
      and small words such as &ldquo;the&rdquo; are ignored, so phrases with several telling words work best.
    </Text>
  );
}
