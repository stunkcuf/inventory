# Inventory Test mobile app

The Expo app runs on iPhone, iPad, and Android. It uses native React Native screens and a local set of records labeled TEST. Inventory, fulfillment, receiving, and physical counts share an in-memory state. The app never calls Anvil or writes to a database.

## Run locally

Install dependencies with `npm ci`, then run `npm start`. Open the development project on a compatible iOS or Android device or simulator. Run `npm test` to check the simulated workflows and `npm run check:bundle` to export both native JavaScript bundles.

## Install the test build

The `preview` EAS profile creates a standalone internal build. From this directory, link it to your team's Expo project, then use `eas build --profile preview --platform all`. Android produces an installable APK. iPhone and iPad use the iOS build, with Apple signing and device registration required for ad hoc distribution. The test build uses the bundle identifier and Android package `com.stunkcuf.inventorytest`.

The version for real inventory needs a secure sign-in and an authenticated Anvil API that uses the existing inventory operations. No production endpoints or credentials are configured in this test project.
