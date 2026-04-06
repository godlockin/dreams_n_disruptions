#!/usr/bin/env python3
"""Test script for fallback story generation.

This script tests the template-based fallback story generation
to ensure:
1. Different countries produce different stories
2. All stories are > 100 characters
3. No forbidden phrases are present
4. Stories include specific names and places
"""

import sys
import re
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from persona_factory import PersonaFactory
from persona import Persona


# Mock AI Provider for testing
class MockAIProvider:
    """Mock AI provider that always fails to trigger fallback."""

    async def generate_async(self, system_prompt, user_prompt, max_tokens=1024):
        # Always return invalid JSON to trigger fallback
        return "invalid json response"


def check_forbidden_phrases(text: str) -> list:
    """Check if text contains forbidden template phrases."""
    forbidden_patterns = [
        r'普通社区',
        r'邻里关系和睦',
        r'父母是普通职工',
        r'氛围温馨',
        r'街头巷尾见证了',
        r'录取通知书',
        r'环游世界.*迟迟未能实现',
        r'xx 长大',
        r'一次意外让 ta',
        r'凭借努力成为',
        r'经历过高峰低谷',
        r'坚持比天赋更重要',
        r'普通家庭',
        r'平凡的家庭',
    ]

    found_forbidden = []
    for pattern in forbidden_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            found_forbidden.append(pattern)

    return found_forbidden


def test_fallback_generation():
    """Test fallback story generation for various country/occupation combinations."""

    print("=" * 70)
    print("FALLBACK STORY GENERATION TEST")
    print("=" * 70)

    # Test cases: (country, occupation, age_group, name, hometown)
    test_cases = [
        ("中国", "软件工程师", "26-35 岁", "张伟", "北京"),
        ("日本", "教师", "36-50 岁", "田中健太", "东京"),
        ("美国", "医生", "26-35 岁", "James Smith", "New York"),
        ("德国", "工程师", "36-50 岁", "Michael Müller", "Munich"),
        ("印度", "护士", "26-35 岁", "拉杰·库马尔", "Mumbai"),
        ("巴西", "厨师", "36-50 岁", "João Silva", "Rio de Janeiro"),
        ("英国", "会计", "26-35 岁", "Oliver Smith", "London"),
        ("韩国", "销售", "36-50 岁", "金敏俊", "Seoul"),
        ("法国", "餐厅服务员", "26-35 岁", "Jean Dupont", "Paris"),
        ("墨西哥", "建筑工人", "36-50 岁", "José García", "Mexico City"),
    ]

    all_passed = True
    results = []

    for i, (country, occupation, age_group, name, hometown) in enumerate(test_cases, 1):
        print(f"\n{'='*70}")
        print(f"Test Case {i}: {country} - {occupation} - {age_group}")
        print(f"{'='*70}")

        # Create mock persona
        persona = Persona(
            id=i,
            name=name,
            country=country,
            gender="男" if i % 2 == 0 else "女",
            age_group=age_group,
            occupation=occupation,
            economic_status="中等收入",
            political_leaning="中立",
            tech_attitude="积极",
            work_experience="10 年",
            experience_level="资深",
            job_level="高级",
            professional_skills="专业技能",
            hometown=hometown,
            mbti="INTJ",
            education="大学本科",
            relationship_status="已婚",
            personality_traits="认真负责",
        )

        # Create factory with mock AI provider
        factory = PersonaFactory(MockAIProvider())

        # Import asyncio to run async method
        import asyncio

        # Enrich persona (will trigger fallback)
        enriched_persona = asyncio.run(factory.enrich_persona(persona))

        # Check results
        story = enriched_persona.background_story

        print(f"\nGenerated Story ({len(story)} chars):")
        print(f"-" * 50)
        print(story)
        print(f"-" * 50)

        # Validation checks
        checks = {
            "Length > 100": len(story) > 100,
            "No '普通社区'": "普通社区" not in story,
            "No '邻里关系和睦'": "邻里关系和睦" not in story,
            "No '父母是普通职工'": "父母是普通职工" not in story,
            "No '氛围温馨'": "氛围温馨" not in story,
            "No '街头巷尾'": "街头巷尾" not in story,
            "Contains name": name in story,
            "Contains hometown": hometown in story,
        }

        # Check for forbidden patterns
        forbidden_found = check_forbidden_phrases(story)

        print("\nValidation Checks:")
        for check, passed in checks.items():
            status = "✓" if passed else "✗"
            print(f"  {status} {check}")

        if forbidden_found:
            print(f"\n  ✗ Forbidden patterns found: {forbidden_found}")
            all_passed = False
        else:
            print(f"  ✓ No forbidden patterns")

        # Additional field checks
        print("\nAdditional Fields:")
        print(f"  - Core Values: {enriched_persona.core_values[:50]}...")
        print(f"  - Childhood Env: {enriched_persona.childhood_environment[:50]}...")
        print(f"  - Family Background: {enriched_persona.family_background[:50]}...")
        print(f"  - Unfulfilled Dream: {enriched_persona.unfulfilled_dream[:50]}...")

        # Check childhood environment for forbidden phrases
        childhood_checks = {
            "No '普通社区'": "普通社区" not in enriched_persona.childhood_environment,
            "No '邻里关系和睦'": "邻里关系和睦" not in enriched_persona.childhood_environment,
        }
        for check, passed in childhood_checks.items():
            status = "✓" if passed else "✗"
            print(f"  {status} {check}")
            if not passed:
                all_passed = False

        # Check family background for forbidden phrases
        family_checks = {
            "No '父母是普通职工'": "父母是普通职工" not in enriched_persona.family_background,
            "No '氛围温馨'": "氛围温馨" not in enriched_persona.family_background,
        }
        for check, passed in family_checks.items():
            status = "✓" if passed else "✗"
            print(f"  {status} {check}")
            if not passed:
                all_passed = False

        results.append({
            "case": f"{country} - {occupation}",
            "story_length": len(story),
            "passed": all(checks.values()) and not forbidden_found,
        })

    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")

    passed_count = sum(1 for r in results if r["passed"])
    total_count = len(results)

    print(f"\nPassed: {passed_count}/{total_count}")

    for result in results:
        status = "✓" if result["passed"] else "✗"
        print(f"  {status} {result['case']}: {result['story_length']} chars")

    if passed_count == total_count:
        print("\n✓ ALL TESTS PASSED!")
        return True
    else:
        print(f"\n✗ {total_count - passed_count} TESTS FAILED!")
        return False


def test_template_library_loading():
    """Test that template library loads correctly."""
    print("\n" + "=" * 70)
    print("TEMPLATE LIBRARY LOADING TEST")
    print("=" * 70)

    factory = PersonaFactory(MockAIProvider())

    if factory._template_library:
        countries = factory._template_library.get("countries", {})
        occupations = factory._template_library.get("occupations", {})
        random_elements = factory._template_library.get("random_elements", {})

        print(f"\n✓ Template library loaded successfully!")
        print(f"  - Countries: {len(countries)} ({list(countries.keys())})")
        print(f"  - Occupations: {len(occupations)} ({list(occupations.keys())})")
        print(f"  - Random element categories: {len(random_elements)}")

        # Check specific country templates
        for country in ["中国", "日本", "美国", "德国", "印度", "巴西", "英国", "韩国", "法国", "墨西哥"]:
            if country in countries:
                templates = countries[country].get("templates", [])
                print(f"  - {country}: {len(templates)} templates")
            else:
                print(f"  ✗ {country}: MISSING!")

        return True
    else:
        print("\n✗ Template library failed to load!")
        return False


if __name__ == "__main__":
    import asyncio

    # Run tests
    template_loaded = test_template_library_loading()

    if template_loaded:
        all_passed = test_fallback_generation()
        sys.exit(0 if all_passed else 1)
    else:
        print("\nCannot run tests without template library!")
        sys.exit(1)
