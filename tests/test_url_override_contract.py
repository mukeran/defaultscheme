"""Source-contract regressions; run with python3 -m unittest discover -s tests."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def source(name):
    return (ROOT / name).read_text()


class URLOverrideContractTests(unittest.TestCase):
    def test_private_interfaces_are_url_typed(self):
        header = source('Tweak/DSPrivateInterfaces.h')
        self.assertIn('- (NSURL *)URLOverrideForURL:(NSURL *)url;', header)
        self.assertIn('completionHandler:(void (^)(NSURL *, NSError *))completion;', header)

    def test_workspace_override_preserves_system_url(self):
        hooks = source('Tweak/DSLSWorkspaceHooks.xm')
        body = re.search(r'- \(NSURL \*\)URLOverrideForURL:.*?\{(.*?)\n\}', hooks, re.S).group(1)
        self.assertIn('return %orig(url);', body)
        self.assertNotIn('preferredApplication', body)
        self.assertNotIn('DSConfiguredBundleIDForURL', body)

    def test_xpc_override_preserves_url_reply(self):
        hooks = source('Tweak/DSLSDOpenClientHooks.xm')
        body = re.search(r'- \(void\)getURLOverrideForURL:.*?\{(.*?)\n\}', hooks, re.S).group(1)
        self.assertIn('%orig(url, completion);', body)
        self.assertNotIn('DSPreferredApplicationForConfiguredOpenURL', body)
        self.assertNotIn('block(preferredApplication', body)

    def test_application_identity_comes_from_application_query(self):
        hooks = source('Tweak/DSLSWorkspaceHooks.xm')
        self.assertIn('applicationForOpeningResource:resolvedURL', hooks)
        self.assertNotIn('DSBundleIdentifierForProxy([workspace URLOverrideForURL:', hooks)

    def test_routing_and_blocking_entrypoints_remain(self):
        lsd = source('Tweak/DSLSDOpenClientHooks.xm')
        workspace = source('Tweak/DSLSWorkspaceHooks.xm')
        for selector in ('canOpenURL:', 'openURL:', 'openAppLink:', 'performOpenOperationWithURL:'):
            self.assertIn(selector, lsd)
        self.assertIn('DSLSDOpenClientHandleBlockedDecision(decision, completion)', lsd)
        self.assertIn('DSConfiguredOpenURLTargetIsAvailable', lsd)
        self.assertIn('DSIsNoAppRule(configuredBundleID)', workspace)
        self.assertIn('DSPreferredApplicationForConfiguredOpenURL', workspace)

    def test_diagnostics_treat_override_as_url(self):
        helper = source('Helper/main.m')
        self.assertEqual(helper.count('id overrideURL = CallID1(workspace, overrideSelector, url);'), 3)
        self.assertEqual(helper.count('[(NSURL *)overrideURL absoluteString]'), 2)
        self.assertNotIn('id proxy = CallID1(workspace, overrideSelector, url);', helper)


if __name__ == '__main__':
    unittest.main()
